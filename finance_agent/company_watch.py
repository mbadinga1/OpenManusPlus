"""Veille entreprises/startups à fort potentiel — deux sources gratuites,
aucune ne nécessite de clé API :

1. Flux RSS (TechCrunch Startups, etc.) filtrés par mots-clés.
2. API de recherche GitHub (publique, non authentifiée) : dépôts récents à
   forte traction, proxy pour repérer des projets/startups en forte
   croissance qui construisent en public.

Rien ici n'envoie de mail, ne publie rien, ne postule à rien — c'est de la
veille, le rapport est le livrable.
"""

import argparse
import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from finance_agent.report import save_report


@dataclass
class FeedItem:
    source: str
    title: str
    link: str
    matched_keywords: list[str]


def fetch_rss_items(feed_url: str, source_name: str, keywords: list[str]) -> list[FeedItem]:
    """Fetches an RSS feed and flags items matching any keyword.

    Args:
        feed_url: URL of the RSS feed to fetch.
        source_name: Human-readable label for this feed, stored on each
            resulting FeedItem.
        keywords: Case-insensitive keywords to match against each item's
            title and description.

    Returns:
        One FeedItem per feed entry, in feed order. matched_keywords is
        empty for an item that matched none.

    Raises:
        requests.HTTPError: If the feed can't be fetched.
        xml.etree.ElementTree.ParseError: If the response isn't valid XML.
    """
    resp = requests.get(feed_url, timeout=20, headers={"User-Agent": "company-watch/1.0"})
    resp.raise_for_status()
    root = ET.fromstring(resp.content)

    items = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        description = (item.findtext("description") or "").strip()
        haystack = f"{title} {description}".lower()
        matched = [kw for kw in keywords if kw.lower() in haystack]
        items.append(FeedItem(source=source_name, title=title, link=link, matched_keywords=matched))
    return items


@dataclass
class RepoSignal:
    full_name: str
    url: str
    stars: int
    created_at: str
    description: str


def fetch_github_signals(topics: list[str], min_stars: int, created_after_days: int) -> list[RepoSignal]:
    """Finds recently-created, high-star GitHub repos matching given topics.

    This is a rough proxy for "fast-growing project", not a verified
    startup list — a broad, open search across all of GitHub by
    topic/keyword, not a fixed list of companies.

    Args:
        topics: Topics or keywords to search for, one GitHub search query
            per entry.
        min_stars: Minimum star count a repo must have to be included.
        created_after_days: Only include repos created within this many
            days of now.

    Returns:
        A deduplicated list of RepoSignal across all topics, in the order
        topics were given (each topic's results sorted by stars
        descending). If GitHub's unauthenticated search rate limit
        (10/min) is hit for a topic, a placeholder RepoSignal explains
        that instead of raising, so one rate-limited topic doesn't lose
        the other topics' results.
    """
    since = (datetime.now(timezone.utc) - timedelta(days=created_after_days)).strftime("%Y-%m-%d")
    signals: list[RepoSignal] = []
    seen = set()

    for topic in topics:
        query = f"{topic} created:>{since} stars:>={min_stars}"
        resp = requests.get(
            "https://api.github.com/search/repositories",
            params={"q": query, "sort": "stars", "order": "desc", "per_page": 10},
            headers={"Accept": "application/vnd.github+json", "User-Agent": "company-watch/1.0"},
            timeout=20,
        )
        if resp.status_code == 403:
            # Unauthenticated rate limit (10/min on search) — stop rather than
            # retry blindly; the report says which topics were skipped.
            signals.append(
                RepoSignal(
                    full_name=f"[limite atteinte sur le mot-clé '{topic}']",
                    url="",
                    stars=0,
                    created_at="",
                    description="Réessayer plus tard, ou ajouter un token GitHub pour une limite plus haute.",
                )
            )
            continue
        resp.raise_for_status()
        for repo in resp.json().get("items", []):
            if repo["full_name"] in seen:
                continue
            seen.add(repo["full_name"])
            signals.append(
                RepoSignal(
                    full_name=repo["full_name"],
                    url=repo["html_url"],
                    stars=repo["stargazers_count"],
                    created_at=repo["created_at"][:10],
                    description=(repo.get("description") or "")[:140],
                )
            )
    return signals


def main() -> None:
    """Runs the RSS + GitHub watch from the CLI, prints and saves a report."""
    parser = argparse.ArgumentParser(description="Veille entreprises/startups (RSS + GitHub)")
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    keywords = config.get("keywords", [])
    feeds = config.get("rss_feeds", [])
    gh_config = config.get("github", {})

    lines = ["## Flux RSS\n"]
    any_match = False
    for feed in feeds:
        try:
            items = fetch_rss_items(feed["url"], feed["name"], keywords)
        except Exception as e:
            lines.append(f"- [erreur sur {feed['name']}: {type(e).__name__}: {e}]")
            continue
        matched_items = [i for i in items if i.matched_keywords]
        lines.append(f"### {feed['name']} ({len(items)} articles, {len(matched_items)} avec mot-clé)\n")
        for i in matched_items[:10]:
            any_match = True
            lines.append(f"- **{i.title}** (mots-clés: {', '.join(i.matched_keywords)})\n  {i.link}")
        if not matched_items:
            lines.append("Aucun article ne correspond aux mots-clés.")
        lines.append("")

    lines.append("## Signaux GitHub (dépôts récents à forte traction)\n")
    if gh_config.get("topics"):
        signals = fetch_github_signals(
            gh_config["topics"],
            gh_config.get("min_stars", 50),
            gh_config.get("created_after_days", 30),
        )
        if signals:
            for s in signals:
                lines.append(f"- **{s.full_name}** ({s.stars}★, créé {s.created_at}) — {s.description}\n  {s.url}")
        else:
            lines.append("Aucun dépôt ne correspond aux critères.")
    else:
        lines.append("Pas de sujets GitHub configurés.")

    body = "\n".join(lines)
    print(body)
    path = save_report("company_watch", "Veille entreprises/startups", body)
    print(f"\nRapport sauvegardé : {path}")


if __name__ == "__main__":
    main()
