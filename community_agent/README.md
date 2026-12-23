# Agent communauté (Facebook / Instagram / WhatsApp)

Même principe que les autres piliers : dossier indépendant, son propre
`.env`, rien n'est publié automatiquement.

## Un choix différent de celui fait pour YouTube — et pourquoi

Pour YouTube, le choix avait été de se connecter via navigateur (comme
Muse), identifiants directs, malgré le risque de blocage par Google.

Pour Facebook/Instagram, le choix ici est l'**API Graph officielle de
Meta**, pas la connexion par navigateur. Deux raisons concrètes, pas une
préférence de principe :
- Meta détecte et bloque l'automatisation par navigateur de façon au moins
  aussi agressive que Google, voire plus sur Instagram spécifiquement.
- Contrairement à certains cas YouTube, l'API officielle couvre exactement
  ce qu'on veut faire ici (lire les commentaires, plus tard publier avec
  l'autorisation `pages_manage_posts`) et elle est **gratuite** — pas de
  compromis de coût à faire pour préférer l'API officielle.

Si ce choix doit être remis en cause (ex. usage qui dépasse ce que l'API
autorise), on en reparle explicitement — même règle que pour les autres
décisions d'architecture de ce projet.

**Mise à jour : une alternative Playwright existe quand même, en plus, pas
à la place.** Sur demande explicite, `playwright_meta.py` ajoute un chemin
par navigateur pour Facebook/Instagram (identifiants directs, comme pour
YouTube), à garder en réserve si l'API Graph se révèle trop limitée en
pratique (scopes refusés, quota). L'API Graph reste le chemin par défaut
pour les raisons ci-dessus — voir "Ce qui est construit" plus bas pour ce
que ce module a révélé en le testant pour de vrai.

## Ce qui est construit et testé réellement

- **`social_watch.py`** — récupère les commentaires récents sur les posts
  Facebook (Page) et Instagram (compte pro), via l'API Graph
  (`graph.facebook.com`). Fetch réseau et traitement (`flatten_*`) sont
  séparés :
  - Le **traitement** est testé avec des données au format réel de l'API
    Graph (vérifié avec des assertions, pas juste lu).
  - Le **fetch réseau** est testé en conditions réelles contre l'API Graph
    en direct (sans vrai token, ce qui n'existe pas dans ce bac à sable) :
    confirmé que l'API répond bien avec une erreur claire et propre
    ("Invalid OAuth access token"), pas un plantage ni un blocage réseau.
- **`watch_community.py`** — CLI qui assemble tout, écrit un rapport et une
  sauvegarde JSON brute des commentaires (pour que `draft_replies.py`
  puisse les reprendre sans refaire l'appel réseau).
- **`draft_replies.py`** — à partir des commentaires collectés, demande à
  l'agent de rédiger des brouillons de réponse, jamais de les publier.
  Classe chaque commentaire (question / compliment / plainte / hostile),
  avec des règles différentes pour chaque catégorie (ex. une plainte
  n'a droit qu'à un accusé de réception neutre, jamais une promesse).
  Testé en `--dry-run` avec un jeu de 3 commentaires fictifs couvrant les
  trois cas (compliment, hostile, question) — le prompt s'assemble
  correctement avec les vraies données JSON.
  **Pas testé** : la génération réelle des brouillons par l'agent (besoin
  d'une vraie clé API Claude, même limite que les autres pillars).
- **`whatsapp_send.py`** — envoi de message sortant via l'API Cloud
  WhatsApp (gratuite, un simple POST authentifié). Testé en direct contre
  l'API réelle avec un faux token : erreur propre de Meta ("Invalid OAuth
  access token"), pas de plantage.
- **`whatsapp_webhook.py`** — serveur Flask qui reçoit les messages
  entrants WhatsApp (Meta appelle cette URL, voir la section WhatsApp plus
  bas). Testé réellement en local : lancé sur `127.0.0.1`, le handshake de
  vérification (`hub.challenge`) et la vérification de signature
  `X-Hub-Signature-256` (HMAC-SHA256) ont été vérifiés avec de vraies
  requêtes HTTP — bon token/bonne signature acceptés, mauvais token/
  signature falsifiée/signature absente tous les trois rejetés (403). Le
  message reçu dans le test a été correctement extrait et sauvegardé dans
  un rapport.
- **`playwright_meta.py`** — alternative par navigateur (Playwright) pour
  se connecter directement à Facebook/Instagram, en plus de l'API Graph
  (jamais à sa place). Testé en conditions réelles contre les vraies pages
  de connexion, pas seulement en lisant leur code :
  - **Bug trouvé et corrigé** : le bouton "Log in" visible n'est pas
    l'`input[type="submit"]` du DOM (qui existe mais est invisible — le
    cliquer bouclait indéfiniment sans jamais aboutir). Corrigé en
    soumettant par `Enter` dans le champ mot de passe — confirmé en
    conditions réelles : avec un faux mot de passe, Facebook et Instagram
    renvoient tous les deux leur vrai message "informations de connexion
    incorrectes", preuve que la soumission atteint bien leurs serveurs.
  - **Risque réel observé, pas seulement supposé** : après quelques
    tentatives rapprochées, Facebook est passé d'un formulaire classique à
    un écran de connexion par QR code — une vraie réponse anti-automatisation
    déclenchée en direct pendant le test, pas une hypothèse. Les tentatives
    répétées ont été arrêtées dès que ça s'est produit.

## Ce qui n'est délibérément pas construit

**Aucune publication automatique.** `draft_replies.py` ne publie rien — le
prompt lui-même l'interdit explicitement et rappelle de valider avant tout
envoi. Passer à la publication réelle nécessiterait le scope
`pages_manage_posts`/`instagram_manage_comments` et, surtout, qu'on en
reparle.

**WhatsApp est maintenant couvert, avec une vraie limite à connaître.**
`whatsapp_webhook.py` est le code du serveur — il doit tourner en continu
sur la tour (pas ici), derrière une URL publique que Meta peut appeler, et
nécessite un numéro WhatsApp Business vérifié par Meta. Ce qui est testé
ici, c'est la logique du serveur (handshake, vérification de signature,
extraction des messages) tournant en local ; ce qui ne peut pas l'être
sans la tour, c'est Meta qui appelle vraiment cette URL en production.

**Playwright pour FB/IG est une deuxième voie, pas encore de troisième
pour YouTube.** Si un besoin similaire se présente pour YouTube (en plus
du pipeline `browser-use` déjà en place), ce sera une étape séparée.

## Utilisation

```
pip install -r community_agent/requirements.txt
cp community_agent/.env.example community_agent/.env
# renseigner META_PAGE_ACCESS_TOKEN, FACEBOOK_PAGE_ID, INSTAGRAM_BUSINESS_ACCOUNT_ID

python community_agent/watch_community.py --limit 10
python community_agent/draft_replies.py --comments-json community_agent/reports/community_watch_<timestamp>.json --dry-run
```

WhatsApp (sur la tour, avec un numéro vérifié et une URL publique) :
```
python community_agent/whatsapp_webhook.py  # nécessite WHATSAPP_VERIFY_TOKEN, WHATSAPP_APP_SECRET
```

## Prochaine étape logique (pas encore faite)

- Déployer `whatsapp_webhook.py` derrière une vraie URL publique sur la
  tour et l'enregistrer dans Meta for Developers — non testable ici.
- Détection fine des commentaires déjà répondus (actuellement :
  `draft_replies.py` traite tous les commentaires remontés, sans vérifier
  si une réponse de la Page existe déjà en dessous).
- Cron, comme les autres veilles.
- Si besoin, actions post-connexion pour `playwright_meta.py` (publier un
  commentaire, etc.) — non construites ni testées ici, seule la connexion
  l'a été.
