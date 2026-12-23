"""Persist what the community/analysis agents produce, so a human can review
it and so there's a durable trace of what the agent did and why — see
youtube_agent/README.md: future hires need to be able to pick this up, not
just trust that "the agent handled it".

Nothing in this module posts, publishes, or changes anything in YouTube
Studio. It only writes a local file.
"""

from datetime import datetime, timezone
from pathlib import Path

REPORTS_DIR = Path(__file__).parent / "reports"


def save_report(task: str, prompt: str, output: str) -> Path:
    """Write a timestamped, human-readable report for one pipeline run.

    task: "community" or "analysis" (matches the run_pipeline.py subcommand).
    prompt: the exact instructions the agent was given — kept for traceability,
        so a reviewer can tell what was asked, not just what came back.
    output: the agent's full run() output (every step, not just the final
        answer — verbose on purpose: see README on leaving clear traces).
    """
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = REPORTS_DIR / f"{task}_{timestamp}_UTC.md"

    content = (
        f"# {task.capitalize()} report — {timestamp} UTC\n\n"
        f"Nothing below was posted or changed automatically; this is a report "
        f"for a human to review.\n\n"
        f"## Task given to the agent\n\n```\n{prompt.strip()}\n```\n\n"
        f"## Agent output\n\n{output.strip()}\n"
    )
    path.write_text(content, encoding="utf-8")
    return path


def latest_report(task: str) -> Path | None:
    """The most recent report for a given task, or None if there is none yet."""
    if not REPORTS_DIR.exists():
        return None
    candidates = sorted(REPORTS_DIR.glob(f"{task}_*_UTC.md"))
    return candidates[-1] if candidates else None
