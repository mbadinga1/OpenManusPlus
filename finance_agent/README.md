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

## Prochaine étape logique (pas encore faite)

- Veille sur entreprises/startups à fort potentiel : nécessite une source
  d'actualité/données (pas encore choisie — à voir si du websearch suffit ou
  si une vraie API d'actualité financière est nécessaire).
- Brancher `stock_watch.py` sur un cron, comme pour YouTube (quotidien, pas
  de "temps réel" minute par minute — voir la discussion sur les limites du
  websearch/polling pour la finance).
