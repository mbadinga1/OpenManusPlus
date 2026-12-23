"""Veille appels d'offres publics français — API ouverte BOAMP (Bulletin
officiel des annonces de marchés publics), gratuite, sans clé.

Ne soumet rien, ne postule à rien — voir tender_agent/README.md pour
pourquoi "postuler" s'arrête volontairement à la veille et au brouillon.
"""

import argparse
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import requests

from tender_agent.report import save_report

API_URL = "https://boamp-datadila.opendatasoft.com/api/records/1.0/search/"


@dataclass
class Tender:
    title: str
    buyer: str
    deadline: str | None
    published: str | None
    url: str
    department: str | None
    market_type: str | None


def search_tenders(
    keyword: str,
    max_results: int,
    department: str | None = None,
    notice_types: tuple[str, ...] = ("Avis de marché",),
) -> list[Tender]:
    """Searches BOAMP for open tenders matching a keyword.

    Args:
        keyword: Free-text search term, passed as-is to the API's
            full-text query.
        max_results: Maximum number of records to fetch from the API
            (before filtering by notice type and deadline below — the
            returned list can be shorter).
        department: Optional French department code (e.g. "75") to
            restrict results geographically.
        notice_types: Which nature_libelle values count as "still
            open" — defaults to only "Avis de marché" (an open call),
            excluding "Résultat de marché" (already awarded) and
            "Rectificatif" (a correction notice), neither of which is
            something to respond to.

    Returns:
        Tenders already past their response deadline are excluded (when a
        deadline is present at all — many archived notices lack one).
        Ordered newest-published first.

    Raises:
        requests.HTTPError: If the API request fails.
    """
    params = {
        "dataset": "boamp",
        "q": keyword,
        "rows": max_results,
        # Attention : sur cette API (opendatasoft v1 ancienne génération),
        # "sort" SANS tiret donne les plus récents en premier ; "-sort"
        # donne les plus anciens. Vérifié à la main (le "-" classique donnait
        # des résultats de 2015 au lieu d'aujourd'hui) — contre-intuitif,
        # mais c'est le comportement réel de cet hôte précis.
        "sort": "dateparution",
    }
    if department:
        params["refine.code_departement"] = department

    resp = requests.get(API_URL, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    now = datetime.now(timezone.utc)
    tenders = []
    for record in data.get("records", []):
        f = record["fields"]

        # "Résultat de marché" / "Rectificatif" ne sont pas des appels
        # auxquels on peut encore répondre — seul "Avis de marché" l'est.
        if notice_types and f.get("nature_libelle") not in notice_types:
            continue

        deadline = f.get("datelimitereponse")
        if deadline:
            try:
                deadline_dt = datetime.fromisoformat(deadline)
                if deadline_dt < now:
                    continue  # déjà clos, inutile de le remonter
            except ValueError:
                pass
        tenders.append(
            Tender(
                title=(f.get("objet") or "(sans titre)").strip(),
                buyer=f.get("nomacheteur", "?"),
                deadline=deadline,
                published=f.get("dateparution"),
                url=f.get("url_avis", ""),
                department=f.get("code_departement"),
                market_type=f.get("type_marche"),
            )
        )
    return tenders


def main() -> None:
    """Runs the BOAMP watch for every configured keyword, prints and saves a report."""
    parser = argparse.ArgumentParser(description="Veille appels d'offres (BOAMP)")
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    keywords = config.get("keywords", [])
    department = config.get("department")
    max_results = config.get("max_results_per_keyword", 10)

    lines = []
    total = 0
    for kw in keywords:
        try:
            tenders = search_tenders(kw, max_results, department)
        except Exception as e:
            lines.append(f"### Mot-clé « {kw} » — erreur: {type(e).__name__}: {e}\n")
            continue

        lines.append(f"### Mot-clé « {kw} » — {len(tenders)} appel(s) d'offres ouvert(s)\n")
        for t in tenders:
            total += 1
            lines.append(
                f"- **{t.title}**\n"
                f"  Acheteur : {t.buyer} | Dépt : {t.department or '?'} | Type : {t.market_type or '?'}\n"
                f"  Publié : {t.published or '?'} | Date limite de réponse : {t.deadline or '?'}\n"
                f"  {t.url}"
            )
        lines.append("")

    body = "\n".join(lines) if lines else "Aucun résultat."
    print(body)
    path = save_report("boamp_watch", "Veille appels d'offres (BOAMP)", body)
    print(f"\n{total} appel(s) d'offres au total. Rapport sauvegardé : {path}")


if __name__ == "__main__":
    main()
