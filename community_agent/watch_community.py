"""CLI : liste les commentaires récents Facebook/Instagram dans un rapport.
Lecture seule — ne répond à rien (voir draft_replies.py pour les brouillons).
"""

import argparse
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from community_agent.report import save_report
from community_agent.social_watch import fetch_ig_comments, fetch_page_comments, flatten_ig_comments, flatten_page_comments

load_dotenv(Path(__file__).parent / ".env")


def main() -> None:
    """Fetches recent FB/IG comments, saves a report and a raw JSON dump.

    The raw JSON dump (same path as the report, .json extension) lets
    draft_replies.py reuse the exact same comments without re-fetching.
    """
    parser = argparse.ArgumentParser(description="Veille commentaires Facebook/Instagram")
    parser.add_argument("--limit", type=int, default=10, help="Nombre de publications récentes à inspecter par plateforme")
    args = parser.parse_args()

    access_token = os.environ.get("META_PAGE_ACCESS_TOKEN")
    page_id = os.environ.get("FACEBOOK_PAGE_ID")
    ig_id = os.environ.get("INSTAGRAM_BUSINESS_ACCOUNT_ID")

    if not access_token:
        raise SystemExit(
            "META_PAGE_ACCESS_TOKEN manquant dans community_agent/.env — voir README.md pour l'obtenir via Meta for Developers."
        )

    comments = []
    lines = []

    if page_id:
        raw = fetch_page_comments(page_id, access_token, args.limit)
        fb_comments = flatten_page_comments(raw)
        comments.extend(fb_comments)
        lines.append(f"## Facebook — {len(fb_comments)} commentaire(s)\n")
        for c in fb_comments:
            lines.append(f"- **{c.author}** sur « {c.post_caption[:50]} » : {c.text}\n  ({c.created_time}, id={c.comment_id})")
    else:
        lines.append("## Facebook — FACEBOOK_PAGE_ID non configuré, ignoré.\n")

    if ig_id:
        raw = fetch_ig_comments(ig_id, access_token, args.limit)
        ig_comments = flatten_ig_comments(raw)
        comments.extend(ig_comments)
        lines.append(f"\n## Instagram — {len(ig_comments)} commentaire(s)\n")
        for c in ig_comments:
            lines.append(f"- **{c.author}** sur « {c.post_caption[:50]} » : {c.text}\n  ({c.created_time}, id={c.comment_id})")
    else:
        lines.append("\n## Instagram — INSTAGRAM_BUSINESS_ACCOUNT_ID non configuré, ignoré.\n")

    body = "\n".join(lines)
    print(body)
    path = save_report("community_watch", "Veille communauté (FB/IG)", body)
    print(f"\n{len(comments)} commentaire(s) au total. Rapport sauvegardé : {path}")

    # Sauvegarde brute pour que draft_replies.py puisse reprendre les mêmes
    # commentaires sans refaire l'appel réseau.
    raw_path = path.with_suffix(".json")
    raw_path.write_text(json.dumps([c.__dict__ for c in comments], ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
