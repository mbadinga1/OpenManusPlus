# Pipeline YouTube — Ed (dernière ligne droite)

Ce dossier ajoute 3 tâches par-dessus l'agent Manus d'OpenManus, sans toucher
au coeur du framework : upload+métadonnées+miniature, triage communauté,
analyse de performance. La création vidéo elle-même reste gérée par le
pipeline existant — on ne touche qu'à ce qui manquait.

## Pourquoi ce choix d'architecture

- **Connexion par navigateur, pas par API officielle** : décision prise
  explicitement malgré le risque connu — Google peut bloquer une connexion
  automatisée (captcha, 2FA, gel de compte). Chaque prompt de tâche a pour
  consigne de s'arrêter et de remonter l'info plutôt que de forcer, si ça
  arrive.
- **Navigateur local via CDP, pas de sandbox Daytona payante** : Chrome tourne
  sur votre machine (la tour), browser-use (déjà intégré à l'agent Manus) s'y
  connecte via `BU_CDP_URL`. Aucun abonnement cloud nécessaire pour cette
  brique.
- **Pas de fichier d'identifiants partagé** : les secrets de ce pipeline
  (`.env`, voir `.env.example`) sont propres à l'agent YouTube, jamais lus par
  les futurs agents finance/business dev.
- **Rien n'est publié sans validation humaine** : upload par défaut en
  `private`, réponses aux commentaires proposées mais jamais postées,
  analyse = rapport, aucun réglage changé automatiquement.
- **Chaque run communauté/analyse écrit un rapport daté** dans
  `youtube_agent/reports/` (non versionné, propre à chaque machine) — la
  tâche de communauté ne publie rien, le rapport EST le livrable qu'un
  humain lit et sur lequel il agit. Sans ça, le travail de l'agent
  n'existerait que dans le défilement d'un terminal, perdu au run suivant.
  C'est aussi ce qui permet à une future personne embauchée de reprendre le
  travail en comprenant ce qui a été fait, pas juste en faisant confiance à
  l'agent.

## Mise en place

1. Sur la tour : lancer Chrome avec le débogage distant ouvert, avec un
   profil dédié déjà connecté au compte YouTube Studio de la chaîne :
   ```
   chrome --remote-debugging-port=9222 --user-data-dir=/chemin/profil-ed
   ```
   (se connecter une première fois à la main dans ce profil — l'agent ne
   doit pas saisir le mot de passe lui-même au premier lancement.)

2. Copier `.env.example` en `.env`, remplir `ANTHROPIC_API_KEY` et
   `BU_CDP_URL` (`http://127.0.0.1:9222` si Chrome tourne en local).

3. Installer les dépendances manquantes :
   ```
   pip install -r requirements.txt
   pip install python-dotenv
   npx -y uvx browser-use --help   # vérifie que uvx/browser-use sont dispo
   ```

4. Config LLM (`config/config.toml`, voir `config/config.example-model-anthropic.toml`) :
   pointer vers Claude. Ne pas renseigner de clé Daytona — on ne l'utilise pas.

## Lancer une tâche

```
PYTHONPATH=. python youtube_agent/run_pipeline.py upload --video out.mp4 --title "..." \
    --description "..." --tags "etudes,etranger" --playlist "Saison 1" \
    --thumbnail thumb.png
# Ou laisser --thumbnail vide pour une génération automatique (titre sur fond,
# gratuit, local, via youtube_agent/make_thumbnail.py — pas d'API payante) :
PYTHONPATH=. python youtube_agent/run_pipeline.py upload --video out.mp4 \
    --title "5 erreurs a eviter pour etudier a l'etranger" --description "..."

PYTHONPATH=. python youtube_agent/run_pipeline.py community --lookback-hours 24

PYTHONPATH=. python youtube_agent/run_pipeline.py analysis --period "7 derniers jours" --lookback-days 7
```

## Automatiser : `autopilot.py`, une seule ligne de cron

Plutôt que deux lignes de cron qu'il faut retoucher à la main (passer la
veille communauté de quotidien à hebdo après deux semaines, comme discuté),
`autopilot.py` décide lui-même de ce qui est dû, à partir d'un petit fichier
d'état local (`.autopilot_state.json`, non versionné, propre à chaque
machine) :

```
# une seule ligne, par exemple toutes les heures — le fichier d'état rend
# le timing exact sans importance
0 * * * *  cd /chemin/vers/openmanus && PYTHONPATH=. .venv/bin/python youtube_agent/autopilot.py >> logs/autopilot.log 2>&1
```

Par défaut : communauté toutes les 24h, analyse tous les 7 jours
(`--community-interval-hours`, `--analysis-interval-days` pour ajuster).
Un échec sur une tâche ne bloque pas l'autre, et seule la tâche réussie met
à jour son horodatage — celle qui a échoué est retentée au passage suivant.
Chaque passage écrit un **digest** (rapport consolidé) qui dit quelles
tâches ont tourné, où trouver leurs rapports, ou ont échoué et pourquoi —
important, cette cadence d'exécution de l'agent est séparée de la cadence de
**relecture humaine** (quotidienne au début, hebdo ensuite) : l'agent peut
très bien se vérifier chaque heure pendant que l'humain ne lit le digest
qu'une fois par jour, puis par semaine.

Pour forcer une tâche hors cadence (test, rattrapage) : `--force-community`
ou `--force-analysis`.

L'upload n'est volontairement pas dans l'autopilot : chaque vidéo doit être
lancée à la main (`run_pipeline.py upload ...`) tant que le flux n'a pas
prouvé sa fiabilité.

## Pourquoi il n'y a pas de `playwright_youtube.py` (contrairement à Meta)

Pour Facebook/Instagram (`community_agent/playwright_meta.py`), une connexion
directe par navigateur a été testée et documentée comme une alternative valable
à l'API Graph. La même chose a été testée ici pour Google/YouTube, avec un
résultat différent — à connaître avant d'investir du temps dessus.

**Testé en conditions réelles** (Playwright + Chromium, comme pour Meta) :
contrairement à Facebook qui affiche son propre formulaire et accepte la
soumission (avant d'éventuellement basculer sur un QR code après plusieurs
tentatives), **Google bloque la tentative avant même d'arriver au mot de
passe** : dès l'étape email, la page `accounts.google.com` redirige vers
`.../v3/signin/rejected` avec le message *"This browser or app may not be
secure"* — sans jamais proposer de champ mot de passe.

Ce n'est pas un faux positif ni un problème de réseau : vérifié que
`navigator.webdriver` vaut `true` et que le user-agent contient littéralement
`HeadlessChrome` — Google détecte à juste titre un navigateur automatisé, et
le bloque par conception avant la saisie de mot de passe. C'est une défense
plus stricte que celle de Facebook, qui elle laisse au moins soumettre le
formulaire.

**Décision prise ici : ne pas construire de contournement.** Masquer ces
marqueurs (user-agent falsifié, `navigator.webdriver` neutralisé, plugins de
type "stealth") reviendrait à construire un outil dont le seul but est de
déjouer une protection anti-automatisation — différent de ce qui a été fait
pour Meta, où le formulaire normal acceptait la soumission sans qu'il soit
nécessaire de dissimuler quoi que ce soit.

**Ce qui reste le bon chemin pour YouTube, et pourquoi il n'est pas concerné
par ce blocage** : le pipeline `run_pipeline.py` existant ne fait justement
pas de connexion scriptée — `browser-use` se connecte via CDP à un Chrome
*déjà* authentifié par un humain sur la tour (voir "Mise en place" ci-dessus).
Aucune tentative de login automatisé n'est faite, donc cette défense de
Google ne s'applique pas à ce flux. C'est aussi pour ça que l'upload sur
YouTube reste sur browser-use/CDP alors que Facebook/Instagram sont passés
par l'API Graph officielle : deux chemins différents, choisis au cas par cas
selon ce que chaque plateforme bloque réellement, pas par principe.

## Ce qui n'est pas encore fait

- Pas testé en conditions réelles (nécessite Chrome + compte connecté sur la
  tour, qui n'existent pas dans cet environnement cloud).
- Pas de gestion de la 2FA/captcha au-delà de "s'arrêter et prévenir" — si ça
  bloque systématiquement, c'est le signal qu'il faut basculer sur l'API
  YouTube officielle pour au moins une partie de ce flux.
