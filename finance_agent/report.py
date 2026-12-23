"""Same pattern as youtube_agent/report.py, duplicated on purpose rather than
shared: each pillar's agent stays self-contained, per the project's rule of
no file shared between the YouTube, finance and business-dev agents.
"""

from datetime import datetime, timezone
from pathlib import Path

REPORTS_DIR = Path(__file__).parent / "reports"


def save_report(task: str, title: str, body: str) -> Path:
    """Writes a timestamped markdown report for one run.

    Args:
        task: Short task name, used as the file name prefix (e.g.
            "stock_watch", "company_watch").
        title: Human-readable title placed at the top of the report.
        body: The report's content.

    Returns:
        Path to the written report file.
    """
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = REPORTS_DIR / f"{task}_{timestamp}_UTC.md"
    content = f"# {title} — {timestamp} UTC\n\nAnalyse seule : aucun ordre n'est passé, rien n'est modifié.\n\n{body.strip()}\n"
    path.write_text(content, encoding="utf-8")
    return path
