# Passation — à lire par la session Claude Code qui tourne sur la tour

Ce document donne tout le contexte nécessaire pour continuer ce projet depuis
la tour (machine locale avec GPU, Chrome, Ollama), sans dépendre de la
session cloud qui a construit tout ce qui existe jusqu'ici. Cette dernière ne
verra plus que les commits poussés sur `origin/ed-youtube-agent` — elle ne
pilote plus le travail à partir de maintenant.

## Le projet, en une phrase

Un système d'agents autonomes, construits par-dessus le framework open
source **OpenManus** (fork : `mbadinga1/OpenManusPlus`, branche
`ed-youtube-agent`), pour une agence média/marketing : gestion de chaîne
YouTube, communauté Facebook/Instagram/WhatsApp, veille finance/stocks,
veille entreprises/startups, veille et brouillons de réponse aux appels
d'offres publics.

## Règles d'architecture — à respecter sans exception

1. **Plusieurs agents spécialisés, jamais un fichier de secrets partagé.**
   Chaque pilier a son propre dossier, son propre `.env` (jamais lu par les
   autres), son propre `report.py` (dupliqué exprès, pas partagé) :
   - `youtube_agent/` — pipeline Ed (upload, miniature, config, communauté,
     analyse, autopilot).
   - `finance_agent/` — calculs d'investissement, veille stocks.
   - `tender_agent/` — veille + brouillon de réponse aux appels d'offres
     (BOAMP).
   - `community_agent/` — Facebook/Instagram (API Graph + alternative
     Playwright), WhatsApp Cloud API.
2. **Rien n'agit seul sur une action irréversible.** Pas d'exécution
   d'ordres de bourse, pas de soumission d'appel d'offres, pas de
   publication automatique sur les réseaux — validation humaine obligatoire
   à chaque fois. C'est écrit en dur dans les prompts des tâches, pas
   seulement dans la doc.
3. **Budget zéro par défaut.** Tout ce qui a été construit utilise des
   sources/outils gratuits (APIs publiques sans clé, Pillow local pour les
   miniatures, Playwright avec le Chromium déjà présent). Toute dépense doit
   être explicitement validée par l'utilisateur avant d'être engagée.
4. **Méthode de travail : toujours tester pour de vrai**, pas seulement lire
   la doc ou supposer que ça marche. Chaque pièce de code construite dans
   cette session a été exécutée réellement (appels réseau en direct,
   données réalistes, serveur local testé au `curl`, navigateur Playwright
   lancé pour de vrai) avant d'être considérée comme faite. Les bugs trouvés
   ainsi sont documentés dans le code (commentaire expliquant le pourquoi),
   le README du pilier concerné, et le message de commit — jamais passés
   sous silence.
5. **Documentation Google-style** sur tout le code Python (Args/Returns/
   Raises) — déjà fait sur l'existant, à maintenir sur le nouveau code.

## État actuel, pilier par pilier (voir le README de chaque dossier pour le détail)

- **`youtube_agent/`** : `run_pipeline.py` (upload/communauté/analyse),
  `make_thumbnail.py` (miniature générée localement), `autopilot.py`
  (planification automatique communauté/analyse, cf. plus bas). Connexion
  par navigateur (browser-use via CDP sur un Chrome déjà authentifié à la
  main), pas par API officielle — décision assumée malgré le risque de
  blocage Google, documentée dans `youtube_agent/README.md`. **Pas encore
  testé de bout en bout avec une vraie tâche agent** (bloqué jusqu'ici sur
  la config LLM — c'est le sujet de ce document).
- **`community_agent/`** : Facebook/Instagram via API Graph (officielle,
  gratuite) en chemin principal, plus `playwright_meta.py` en alternative
  testée — avec deux vraies trouvailles documentées : le bouton de connexion
  visible n'est pas l'élément `submit` du DOM (corrigé via `Enter` dans le
  champ mot de passe), et Facebook bascule sur un écran QR code après
  plusieurs tentatives rapprochées (risque réel observé, pas supposé).
  WhatsApp Cloud API : envoi et réception testés (serveur webhook local
  validé au `curl`), déploiement réel en attente d'une URL publique.
- **`finance_agent/`** : calculs d'investissement (testés par assertions),
  veille stocks via yfinance/Yahoo Finance (gratuit), veille
  entreprises/startups via RSS + recherche GitHub publique (gratuit).
  Aucune exécution d'ordre construite, par choix.
- **`tender_agent/`** : veille BOAMP (avec un bug de tri d'API réellement
  trouvé et documenté) + génération de brouillon de réponse. S'arrête
  volontairement au brouillon — jamais de soumission automatique.
- **Important, testé et documenté dans `youtube_agent/README.md`** : une
  tentative de connexion scriptée à Google (comme celle qui marche pour
  Meta) a été testée et **bloquée dès l'étape email** par la détection
  anti-bot de Google (`navigator.webdriver` vrai, user-agent
  `HeadlessChrome` détecté honnêtement, pas un faux positif). Décision
  prise : ne pas construire de contournement (ça reviendrait à déjouer une
  protection anti-automatisation). Le chemin via browser-use/CDP sur un
  Chrome déjà connecté à la main reste le bon, et n'est pas concerné par ce
  blocage puisqu'il ne fait aucune connexion scriptée.

## Ce qui bloque maintenant, et pourquoi ce document existe

Le pipeline a besoin d'un LLM pour tourner (l'agent Manus d'OpenManus).
Jusqu'ici, aucune tâche réelle n'a pu être exécutée de bout en bout car la
session cloud n'a ni clé API Claude ni accès à un modèle local.

**Décision de l'utilisateur : pas de clé API payante. Utiliser un LLM local
via Ollama (Muse Spark/Glimmer, ou tout autre modèle Ollama déjà disponible
sur la tour) plutôt que Claude ou une autre API cloud.**

### Config à faire sur la tour

1. Vérifier qu'Ollama tourne et que le modèle voulu est bien tiré :
   ```bash
   ollama list
   # si absent, tirer le modèle (vérifier le tag exact sur ollama.com/library
   # au moment de le faire — ne pas supposer un nom de tag sans vérifier)
   ollama pull <nom-du-modele>
   ```
2. Modifier `config/config.toml` (fichier non versionné, local à la
   machine — voir `config/config.example-model-ollama.toml` pour le modèle
   d'origine) :
   ```toml
   [llm]
   api_type = 'ollama'
   model = "<nom-du-modele-ollama>"
   base_url = "http://localhost:11434/v1"
   api_key = "ollama"
   max_tokens = 4096
   temperature = 0.0

   [llm.vision]
   api_type = 'ollama'
   model = "<nom-du-modele-ollama-vision-si-disponible>"
   base_url = "http://localhost:11434/v1"
   api_key = "ollama"
   max_tokens = 4096
   temperature = 0.0

   # Section exigée par le chargeur de config d'OpenManus même si inutilisée :
   [daytona]
   daytona_api_key = "unused"
   ```
3. `youtube_agent/.env` (copié depuis `.env.example`) : laisser
   `ANTHROPIC_API_KEY` vide (il n'est pas lu par le code — la config LLM
   vient uniquement de `config/config.toml`), renseigner seulement :
   ```
   BU_CDP_URL=http://127.0.0.1:9222
   ```
4. **Point de vigilance à vérifier réellement, pas à supposer** : certains
   modèles Ollama n'ont pas (ou mal) le function calling / tool-use dont
   l'agent Manus a besoin pour piloter `browser-use` et les autres outils.
   Avant de lancer une vraie tâche, tester d'abord une requête simple avec
   tool-calling vers le modèle choisi, ou lire la doc du modèle sur Ollama,
   pour confirmer qu'il supporte ça. Si le modèle plante ou boucle sans
   jamais appeler d'outil, c'est probablement la cause.

### Prochaine étape concrète une fois la config faite

```bash
cd ~/OpenManusPlus   # ou le chemin du clone sur la tour
source .venv/bin/activate
PYTHONPATH=. python youtube_agent/run_pipeline.py community --lookback-hours 24
```

C'est la tâche la moins risquée pour un premier vrai test de bout en bout
(lecture seule, pas de publication). Si ça marche, enchaîner sur `analysis`,
puis seulement ensuite sur `upload` avec une vidéo de test en `private`.

## Attentes pour la suite du travail (sur la tour)

- Continuer à tester chaque chose réellement avant de la considérer faite —
  c'est la méthode suivie depuis le début de ce projet, pas une option.
- Documenter toute vraie trouvaille (bug, blocage, comportement inattendu)
  dans le README du pilier concerné et dans le message de commit — jamais
  glisser dessus.
- Respecter les garde-fous de la section "Règles d'architecture" ci-dessus
  sans exception, même sous "agis en autonomie" — ils ne sont pas
  négociables par défaut, seul l'utilisateur peut les lever explicitement.
- Committer et pousser sur `origin ed-youtube-agent` au fur et à mesure
  (pas de gros commit monolithique à la fin) — c'est ce que la session
  cloud continuera de voir.
