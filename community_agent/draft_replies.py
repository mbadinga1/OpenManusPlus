"""Génère des brouillons de réponse pour des commentaires déjà collectés
par watch_community.py — jamais publiés automatiquement.

Pure génération de texte, pas d'interaction web : OPENMANUS_DISABLE_BROWSER_USE
est activé pour éviter une tentative de connexion browser-use inutile ici.
"""

import argparse
import asyncio
import json
import os
from pathlib import Path

os.environ.setdefault("OPENMANUS_DISABLE_BROWSER_USE", "true")

from community_agent.report import save_report  # noqa: E402

PROMPTS_DIR = Path(__file__).parent / "prompts"
AGENT_CREATE_TIMEOUT_SECONDS = 60


def build_prompt(comments: list[dict]) -> str:
    """Fills the community-reply prompt template with real comment data.

    Args:
        comments: List of comment dicts, as produced by
            watch_community.py's JSON dump (platform, author, text, etc.).

    Returns:
        The filled-in prompt text, ready to hand to the agent.
    """
    template = (PROMPTS_DIR / "community_reply_task.md").read_text(encoding="utf-8")
    return template.format(comments_json=json.dumps(comments, ensure_ascii=False, indent=2))


async def _run(prompt: str) -> str:
    """Runs the Manus agent on a reply-drafting prompt and returns its output.

    Args:
        prompt: The filled-in community-reply prompt.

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
    """Loads collected comments, builds the prompt, and drafts replies."""
    parser = argparse.ArgumentParser(description="Brouillons de réponse communauté FB/IG")
    parser.add_argument(
        "--comments-json",
        required=True,
        type=Path,
        help="Fichier JSON produit par watch_community.py (<rapport>.json)",
    )
    parser.add_argument("--dry-run", action="store_true", help="N'affiche que le prompt assemblé, sans appeler l'agent")
    args = parser.parse_args()

    comments = json.loads(args.comments_json.read_text(encoding="utf-8"))
    if not comments:
        print("Aucun commentaire à traiter.")
        return

    prompt = build_prompt(comments)
    if args.dry_run:
        print(prompt)
        return

    output = asyncio.run(_run(prompt))
    print(output)
    path = save_report("community_replies", "Brouillons de réponse communauté", output)
    print(f"\nBrouillons sauvegardés : {path}")


if __name__ == "__main__":
    main()
