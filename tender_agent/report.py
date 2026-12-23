"""Same report-per-run pattern as the other pillars, duplicated on purpose —
each agent folder stays self-contained, no file shared between pillars.
"""

from datetime import datetime, timezone
from pathlib import Path

REPORTS_DIR = Path(__file__).parent / "reports"


def save_report(task: str, title: str, body: str) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = REPORTS_DIR / f"{task}_{timestamp}_UTC.md"
    content = f"# {title} — {timestamp} UTC\n\nVeille seule : rien n'est soumis, rien n'est postulé automatiquement.\n\n{body.strip()}\n"
    path.write_text(content, encoding="utf-8")
    return path
