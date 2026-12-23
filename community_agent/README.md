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

## Ce qui n'est délibérément pas construit

**Aucune publication automatique.** `draft_replies.py` ne publie rien — le
prompt lui-même l'interdit explicitement et rappelle de valider avant tout
envoi. Passer à la publication réelle nécessiterait le scope
`pages_manage_posts`/`instagram_manage_comments` et, surtout, qu'on en
reparle.

**WhatsApp n'est pas couvert dans ce lot.** L'API WhatsApp Business Cloud
fonctionne par **webhook** (Meta pousse les messages entrants vers une URL
publique qu'on expose), pas par un fetch périodique comme Facebook/
Instagram. C'est structurellement différent : il faut un serveur qui écoute
en continu, un numéro de téléphone vérifié par Meta, et une URL publique
accessible — rien de tout ça n'existe ou ne se teste depuis ce bac à sable.
À construire séparément, sur la tour, une fois ces prérequis en place.

## Utilisation

```
pip install -r community_agent/requirements.txt
cp community_agent/.env.example community_agent/.env
# renseigner META_PAGE_ACCESS_TOKEN, FACEBOOK_PAGE_ID, INSTAGRAM_BUSINESS_ACCOUNT_ID

python community_agent/watch_community.py --limit 10
python community_agent/draft_replies.py --comments-json community_agent/reports/community_watch_<timestamp>.json --dry-run
```

## Prochaine étape logique (pas encore faite)

- WhatsApp Business Cloud API (webhook + numéro vérifié) — pilier séparé.
- Détection fine des commentaires déjà répondus (actuellement :
  `draft_replies.py` traite tous les commentaires remontés, sans vérifier
  si une réponse de la Page existe déjà en dessous).
- Cron, comme les autres veilles.
