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

## Ce qui n'est délibérément pas construit

**"Postuler" ne va pas plus loin que la veille et, plus tard, un brouillon.**
Soumettre une réponse à un appel d'offres est un engagement envers un tiers,
généralement irréversible une fois envoyé (prix, délais, conditions qui
lient l'entreprise). C'est le même niveau de gravité que l'exécution d'ordres
en bourse : paper trading d'abord côté finance, validation humaine
systématique ici, non négociable tant qu'on n'en reparle pas explicitement.

Rien dans ce dossier ne remplit ni n'envoie de dossier de candidature.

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

## Prochaine étape logique (pas encore faite)

- TED (Tenders Electronic Daily), l'équivalent européen du BOAMP, pour les
  appels d'offres au-delà de la France — même logique, autre API ouverte.
- Un brouillon de réponse pré-rempli à partir d'un appel repéré (toujours
  à valider et compléter par un humain avant tout envoi).
- Cron quotidien, comme les autres veilles.
