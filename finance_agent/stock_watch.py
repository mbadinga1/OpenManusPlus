"""Stock watchlist with threshold alerts — free data via yfinance (Yahoo
Finance), no broker, no paid API, no order ever placed here.

Usage:
    python finance_agent/stock_watch.py --watchlist finance_agent/watchlist.example.json

Each entry in the watchlist JSON:
    {"ticker": "AAPL", "above": 350, "below": 300, "note": "optional context"}
"above"/"below" are optional; omit either to only watch the other side.
"""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import yfinance as yf

from finance_agent.report import save_report


@dataclass
class Quote:
    ticker: str
    price: float
    previous_close: float
    change_pct: float


def get_quote(ticker: str) -> Quote:
    t = yf.Ticker(ticker)
    fast = t.fast_info
    price = fast["last_price"]
    previous_close = fast["previous_close"]
    change_pct = round((price - previous_close) / previous_close * 100, 2)
    return Quote(ticker=ticker, price=round(price, 2), previous_close=round(previous_close, 2), change_pct=change_pct)


@dataclass
class Alert:
    ticker: str
    kind: str  # "above" or "below"
    threshold: float
    price: float


def check_thresholds(quote: Quote, above: float | None, below: float | None) -> list[Alert]:
    alerts = []
    if above is not None and quote.price >= above:
        alerts.append(Alert(quote.ticker, "above", above, quote.price))
    if below is not None and quote.price <= below:
        alerts.append(Alert(quote.ticker, "below", below, quote.price))
    return alerts


def run_watchlist(watchlist: list[dict]) -> tuple[list[Quote], list[Alert]]:
    quotes, alerts = [], []
    for entry in watchlist:
        ticker = entry["ticker"]
        try:
            quote = get_quote(ticker)
        except Exception as e:
            quotes.append(Quote(ticker=ticker, price=float("nan"), previous_close=float("nan"), change_pct=float("nan")))
            print(f"[warn] {ticker}: impossible de récupérer le cours ({type(e).__name__}: {e})")
            continue
        quotes.append(quote)
        alerts.extend(check_thresholds(quote, entry.get("above"), entry.get("below")))
    return quotes, alerts


def main() -> None:
    parser = argparse.ArgumentParser(description="Veille stocks avec alertes de seuil")
    parser.add_argument("--watchlist", required=True, type=Path)
    args = parser.parse_args()

    watchlist = json.loads(args.watchlist.read_text(encoding="utf-8"))
    quotes, alerts = run_watchlist(watchlist)

    lines = ["## Cours relevés\n"]
    for q in quotes:
        lines.append(f"- **{q.ticker}** : {q.price} (veille : {q.previous_close}, {q.change_pct:+}%)")

    lines.append("\n## Alertes déclenchées\n")
    if alerts:
        for a in alerts:
            lines.append(f"- ⚠️ **{a.ticker}** a franchi le seuil {a.kind}={a.threshold} (cours actuel : {a.price})")
    else:
        lines.append("Aucune.")

    body = "\n".join(lines)
    print(body)
    path = save_report("stock_watch", "Veille stocks", body)
    print(f"\nRapport sauvegardé : {path}")


if __name__ == "__main__":
    main()
