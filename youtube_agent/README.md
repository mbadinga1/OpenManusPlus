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

## Automatiser (cadence quotidienne puis hebdo)

Une fois testé manuellement plusieurs fois avec succès, un cron sur la tour :

```
# quotidien les 2 premières semaines
0 9 * * *  cd /chemin/vers/openmanus && PYTHONPATH=. .venv/bin/python youtube_agent/run_pipeline.py community --lookback-hours 24 >> logs/community.log 2>&1

# hebdo ensuite (à activer en désactivant la ligne au-dessus)
0 9 * * 1  cd /chemin/vers/openmanus && PYTHONPATH=. .venv/bin/python youtube_agent/run_pipeline.py analysis --period "7 derniers jours" --lookback-days 7 >> logs/analysis.log 2>&1
```

L'upload n'est volontairement pas sur un cron au départ : chaque vidéo doit
être lancée à la main tant que le flux n'a pas prouvé sa fiabilité.

## Ce qui n'est pas encore fait

- Pas testé en conditions réelles (nécessite Chrome + compte connecté sur la
  tour, qui n'existent pas dans cet environnement cloud).
- Pas de gestion de la 2FA/captcha au-delà de "s'arrêter et prévenir" — si ça
  bloque systématiquement, c'est le signal qu'il faut basculer sur l'API
  YouTube officielle pour au moins une partie de ce flux.
