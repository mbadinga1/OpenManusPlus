# Agent appels d'offres (business dev)

Même principe que les autres piliers (`youtube_agent/`, `finance_agent/`) :
dossier indépendant, pas de secrets partagés. Ici, aucune clé n'est même
nécessaire — l'API BOAMP est ouverte.

## Ce qui est construit et testé réellement

**`boamp_watch.py`** — veille sur les appels d'offres publics français, via
l'API ouverte du BOAMP (Bulletin officiel des annonces de marchés publics,
`boamp-datadila.opendatasoft.com`), gratuite, sans clé.

Deux bugs trouvés et corrigés en testant avec de vraies requêtes (pas
seulement en lisant la doc) :
1. **Le sens du tri est contre-intuitif sur cet hôte précis** : `sort=dateparution`
   (sans tiret) donne les plus récents en premier ; `sort=-dateparution`
   donne les plus anciens. Vérifié à la main — avant la correction, toutes
   les requêtes de test ne remontaient que des annonces de 2015-2017.
2. **Filtrage par type d'avis nécessaire** : le flux mélange "Avis de marché"
   (un vrai appel auquel on peut répondre), "Résultat de marché" (attribution
   déjà faite, inutile) et "Rectificatif". Par défaut, seul "Avis de marché"
   est gardé.

Après correction, testé avec de vrais mots-clés le jour même (23/12/2026) :
8 appels d'offres réels et encore ouverts remontés sur 3 mots-clés, avec des
dates de publication du jour et des délais de réponse jusqu'à fin
janvier/février 2027 — vérifié ligne par ligne, pas juste "ça ne plante pas".

**`draft_response.py`** — génère un brouillon d'argumentaire de candidature
pour un appel repéré par `boamp_watch.py`. Réutilise `search_tenders()`
directement (pas de duplication de la logique BOAMP), remplit le prompt
`prompts/draft_response_task.md` avec les vraies données de l'appel + un
profil d'entreprise (faits publics, pas des secrets — nom, SIRET, activité,
références passées, points forts), puis appelle l'agent Manus pour rédiger
le texte.

Testé réellement jusqu'à la limite de ce que ce bac à sable permet :
- `--dry-run` (sans appeler l'agent, donc sans consommer de tokens) vérifié
  avec un vrai appel d'offres du jour (vidéoprotection, Ville de Beaucaire) —
  toutes les variables du prompt se remplissent correctement, aucun trou.
- Cas limite testé : un index `--pick` hors limite renvoie une erreur claire
  ("Seulement N résultat(s)...") plutôt qu'un plantage.
- **Pas testé** : la génération réelle du texte par l'agent, qui demande une
  vraie clé API Claude (même limite que l'upload YouTube — à faire tourner
  sur la vraie machine). Pas de navigateur nécessaire ici en revanche
  (`OPENMANUS_DISABLE_BROWSER_USE=true` est activé automatiquement, c'est de
  la génération de texte pure, pas une interaction web).

## Ce qui n'est délibérément pas construit

**"Postuler" ne va pas plus loin que ce brouillon.** Soumettre une réponse à
un appel d'offres est un engagement envers un tiers, généralement
irréversible une fois envoyé (prix, délais, conditions qui lient
l'entreprise). C'est le même niveau de gravité que l'exécution d'ordres en
bourse : paper trading d'abord côté finance, validation humaine systématique
ici, non négociable tant qu'on n'en reparle pas explicitement.

Rien dans ce dossier ne remplit ni n'envoie de dossier de candidature. Le
prompt du brouillon rappelle lui-même à l'agent de lister les pièces
manquantes plutôt que de les inventer, et de terminer par un rappel "à
valider avant envoi".

## Utilisation

```
pip install requests

python tender_agent/boamp_watch.py --config tender_agent/config.example.json
```

Format de la config (JSON) :
```json
{
  "keywords": ["vidéo", "communication digitale", "intelligence artificielle"],
  "department": null,
  "max_results_per_keyword": 10
}
```
`department` est optionnel (code département français, ex. `"75"`) pour
restreindre géographiquement.

Brouillon de réponse, d'abord en vérification sans consommer de tokens :
```
python tender_agent/draft_response.py --keyword "vidéo" --pick 0 \
    --company-profile tender_agent/company_profile.example.json --dry-run
```
Puis, pour de vrai (nécessite une clé API Claude valide dans `config/config.toml`) :
```
python tender_agent/draft_response.py --keyword "vidéo" --pick 0 \
    --company-profile tender_agent/company_profile.example.json
```
Copier `company_profile.example.json` et renseigner les vrais faits de
l'entreprise avant usage réel — rien n'est inventé par l'agent au-delà de ce
fichier.

## Prochaine étape logique (pas encore faite)

- TED (Tenders Electronic Daily), l'équivalent européen du BOAMP, pour les
  appels d'offres au-delà de la France — même logique, autre API ouverte.
- Tester `draft_response.py` en conditions réelles (vraie clé API) pour
  vérifier la qualité du texte généré, pas seulement l'assemblage du prompt.
- Cron quotidien, comme les autres veilles.
