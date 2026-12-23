"""Génère un brouillon de réponse à un appel d'offres repéré par
boamp_watch.py — un texte à relire et compléter, jamais envoyé seul.

Ne nécessite pas de navigateur (pas d'upload, pas de formulaire en ligne) :
c'est de la génération de texte pure, donc OPENMANUS_DISABLE_BROWSER_USE
est activé pour ne pas tenter une connexion browser-use inutile ici.
"""

import argparse
import asyncio
import json
import logging
import os
from pathlib import Path

os.environ.setdefault("OPENMANUS_DISABLE_BROWSER_USE", "true")

from tender_agent.boamp_watch import search_tenders  # noqa: E402
from tender_agent.report import save_report  # noqa: E402

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).parent / "prompts"
AGENT_CREATE_TIMEOUT_SECONDS = 60


def build_prompt(tender, company: dict) -> str:
    """Fills the draft-response prompt template with real tender and company data.

    Args:
        tender: A Tender (from boamp_watch.search_tenders) to respond to.
        company: Company profile dict (see company_profile.example.json) —
            public facts only (name, SIRET, activity, references,
            strengths), never credentials. Missing fields are rendered as
            an explicit "aucune renseignée"/"aucun renseigné" rather than
            left blank, so the agent doesn't mistake an unset field for
            an empty string it should fill in itself.

    Returns:
        The filled-in prompt text, ready to hand to the agent.
    """
    template = (PROMPTS_DIR / "draft_response_task.md").read_text(encoding="utf-8")
    return template.format(
        tender_title=tender.title,
        tender_buyer=tender.buyer,
        tender_department=tender.department or "?",
        tender_market_type=tender.market_type or "?",
        tender_deadline=tender.deadline or "non précisée dans l'avis",
        tender_url=tender.url,
        company_name=company.get("name", ""),
        company_activity=company.get("activity", ""),
        company_siret=company.get("siret", ""),
        company_creation_year=company.get("creation_year", ""),
        company_team_size=company.get("team_size", ""),
        company_certifications=", ".join(company.get("certifications", [])) or "aucune renseignée",
        company_past_references="; ".join(company.get("past_references", [])) or "aucune renseignée",
        company_strengths="; ".join(company.get("strengths", [])) or "aucun renseigné",
    )


async def _run(prompt: str) -> str:
    """Runs the Manus agent on a drafting prompt and returns its output.

    Args:
        prompt: The filled-in draft-response prompt.

    Returns:
        The agent's full run() output.

    Raises:
        RuntimeError: If creating the agent takes longer than
            AGENT_CREATE_TIMEOUT_SECONDS, usually an invalid or missing
            Claude API key in config/config.toml.
    """
    from app.agent.manus import Manus  # import tardif : lourd, inutile pour --dry-run

    try:
        agent = await asyncio.wait_for(Manus.create(), timeout=AGENT_CREATE_TIMEOUT_SECONDS)
    except asyncio.TimeoutError:
        raise RuntimeError(
            f"La création de l'agent a dépassé {AGENT_CREATE_TIMEOUT_SECONDS}s. "
            "Vérifier la clé API Claude dans config/config.toml."
        ) from None
    try:
        output = await agent.run(prompt)
    finally:
        await agent.cleanup()
    return output


def main() -> None:
    """Picks a tender by keyword/index, builds the prompt, and drafts a response."""
    parser = argparse.ArgumentParser(description="Brouillon de réponse à un appel d'offres (BOAMP)")
    parser.add_argument("--keyword", required=True, help="Mot-clé utilisé pour retrouver l'appel sur BOAMP")
    parser.add_argument("--pick", type=int, default=0, help="Index (0-based) du résultat à choisir")
    parser.add_argument("--company-profile", required=True, type=Path)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="N'affiche que le prompt assemblé, sans appeler l'agent (pour vérifier les données avant de consommer des tokens)",
    )
    args = parser.parse_args()

    tenders = search_tenders(args.keyword, max_results=max(args.pick + 1, 5))
    if args.pick >= len(tenders):
        raise SystemExit(
            f"Seulement {len(tenders)} résultat(s) pour « {args.keyword} », impossible de choisir l'index {args.pick}."
        )
    tender = tenders[args.pick]
    company = json.loads(args.company_profile.read_text(encoding="utf-8"))
    prompt = build_prompt(tender, company)

    if args.dry_run:
        print(prompt)
        return

    output = asyncio.run(_run(prompt))
    print(output)
    path = save_report("draft_response", f"Brouillon — {tender.title[:60]}", output)
    print(f"\nBrouillon sauvegardé : {path}")


if __name__ == "__main__":
    main()
