# Agent finance/stocks

Premier lot du pilier finance, en suivant le même principe que
`youtube_agent/` : dossier indépendant, pas de secrets partagés, rien n'agit
sur un vrai compte.

## Ce qui est construit et testé réellement

- **`investment_calc.py`** — calculs purs, sans réseau ni clé : taille de
  position selon un % de risque, ratio risque/récompense, projection
  d'intérêts composés, simulation de DCA (investissement périodique). Testé
  avec des valeurs connues à l'avance (ex. 10 000€, risque 1%, entrée 50,
  stop 48 → 50 actions, 100€ à risque — vérifié par assertion, pas juste lu).
- **`stock_watch.py`** — cours boursiers gratuits via `yfinance` (Yahoo
  Finance, pas de clé API), alertes de seuil (au-dessus / en-dessous d'un
  prix). Testé avec de vrais cours (AAPL, MSFT) et un seuil volontairement
  bas pour vérifier que l'alerte se déclenche bien, et un seuil volontairement
  haut pour vérifier qu'elle ne se déclenche pas à tort.
- **`report.py`** — même principe que côté YouTube : chaque veille écrit un
  rapport daté dans `finance_agent/reports/` (non versionné). Aucune analyse
  seule ne modifie quoi que ce soit.
- **`company_watch.py`** — veille entreprises/startups à fort potentiel, deux
  sources gratuites, pas de clé API :
  - **Flux RSS** (TechCrunch Startups, etc.) filtrés par mots-clés
    configurables (ex. "raises $", "Series A"). Testé avec le vrai flux :
    8 levées de fonds détectées sur 20 articles le jour du test.
  - **Recherche GitHub publique** (non authentifiée) : dépôts récents à forte
    traction par mot-clé/sujet, large par construction (pas une liste
    d'entreprises ciblées — une recherche ouverte sur tout GitHub). Testé
    réellement : résultats cohérents triés par étoiles, avec repli propre si
    la limite de requêtes (10/min sans jeton) est atteinte.

## Ce qui n'est délibérément pas construit

**Aucune exécution d'ordre réel.** Ni ici, ni ailleurs dans ce projet, sans
qu'on en reparle explicitement. Rappel de ce qui avait été posé en amont :
- Paper trading (simulation) avant tout ordre réel.
- Plafonds de risque codés en dur.
- Validation humaine obligatoire avant tout ordre réel, au minimum au début.

`investment_calc.py` sert déjà à calculer la taille d'une position — ça ne
veut pas dire que l'agent passe l'ordre. C'est un outil d'aide à la décision,
pas une gâchette.

## Utilisation

```
pip install -r finance_agent/requirements.txt

python finance_agent/stock_watch.py --watchlist finance_agent/watchlist.example.json
```

Format du watchlist (JSON, `above`/`below` optionnels chacun) :
```json
[{"ticker": "AAPL", "above": 350, "below": 300, "note": "optionnel"}]
```

Format de la config veille entreprises (JSON) :
```json
{
  "keywords": ["raises $", "Series A", "seed round"],
  "rss_feeds": [{"name": "TechCrunch Startups", "url": "https://techcrunch.com/category/startups/feed/"}],
  "github": {"topics": ["ai-agent", "fintech"], "min_stars": 200, "created_after_days": 60}
}
```

## Prochaine étape logique (pas encore faite)

- Un token GitHub (gratuit) ferait passer la limite de requêtes de 10/min à
  bien plus — à ajouter en `.env` si la veille GitHub tourne souvent.
- Brancher les trois veilles (`stock_watch.py`, `company_watch.py`) sur un
  cron, comme pour YouTube (quotidien, pas de "temps réel" minute par minute
  — voir la discussion sur les limites du websearch/polling pour la finance).
