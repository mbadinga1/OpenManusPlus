"""Same report-per-run pattern as the other pillars, duplicated on purpose —
no file shared between pillars."""

from datetime import datetime, timezone
from pathlib import Path

REPORTS_DIR = Path(__file__).parent / "reports"


def save_report(task: str, title: str, body: str) -> Path:
    """Writes a timestamped markdown report for one run.

    Args:
        task: Short task name, used as the file name prefix (e.g.
            "community_watch", "whatsapp_inbound").
        title: Human-readable title placed at the top of the report.
        body: The report's content.

    Returns:
        Path to the written report file.
    """
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = REPORTS_DIR / f"{task}_{timestamp}_UTC.md"
    content = f"# {title} — {timestamp} UTC\n\nVeille/brouillon seul : rien n'est publié ni envoyé.\n\n{body.strip()}\n"
    path.write_text(content, encoding="utf-8")
    return path
