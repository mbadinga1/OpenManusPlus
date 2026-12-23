"""Self-scheduling entry point for the YouTube pipeline's recurring tasks.

Runs community triage and performance analysis on their own cadence, from a
single cron line, instead of two separate cron entries that a human has to
remember to re-tune by hand (e.g. switching community checks from daily to
weekly after the first two weeks). The agent decides for itself what is due,
from a small local state file (.autopilot_state.json, gitignored — specific
to each machine, never shared between agents/pillars, holds only
timestamps, no credentials).

This does not replace human review. It produces a digest report after each
run so a human can decide how often *they* read it (daily at first, weekly
later, as discussed) — that review cadence is a human choice, independent
of how often the agent itself checks in.

Usage (one cron line, e.g. hourly — the state file makes the exact timing
forgiving):

    0 * * * * cd /path/to/openmanus && PYTHONPATH=. .venv/bin/python \
        youtube_agent/autopilot.py >> logs/autopilot.log 2>&1
"""

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from youtube_agent.report import latest_report, save_report
from youtube_agent.run_pipeline import _load_prompt, _run

STATE_PATH = Path(__file__).parent / ".autopilot_state.json"


def load_state(path: Path = STATE_PATH) -> dict:
    """Loads the autopilot's last-run state.

    Args:
        path: Path to the state file.

    Returns:
        The stored state dict, or an empty dict if the file doesn't exist
        yet or can't be parsed (treated as "nothing has run yet" rather
        than raising, since a corrupt state file shouldn't block the
        pipeline — it just means every task looks due again).
    """
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def save_state(state: dict, path: Path = STATE_PATH) -> None:
    """Writes the autopilot's last-run state.

    Args:
        state: The state dict to persist.
        path: Path to write the state file to.
    """
    path.write_text(json.dumps(state, indent=2), encoding="utf-8")


def hours_since(iso_timestamp: str | None, now: datetime) -> float:
    """Hours elapsed since a stored ISO timestamp.

    Args:
        iso_timestamp: An ISO-8601 timestamp string, or None.
        now: The current time to measure against.

    Returns:
        Hours elapsed, or float("inf") if iso_timestamp is None or
        unparseable — so a task with no valid record of ever having run
        is always treated as due.
    """
    if not iso_timestamp:
        return float("inf")
    try:
        last = datetime.fromisoformat(iso_timestamp)
    except ValueError:
        return float("inf")
    return (now - last).total_seconds() / 3600


def plan_run(
    state: dict,
    community_interval_hours: float,
    analysis_interval_days: float,
    now: datetime,
) -> dict:
    """Decides which recurring tasks are due.

    Pure decision logic, deliberately separated from actually running the
    tasks (which needs a real agent and network) so it can be tested with
    fabricated state and timestamps alone.

    Args:
        state: The autopilot's stored state (see load_state()).
        community_interval_hours: Minimum hours between community runs.
        analysis_interval_days: Minimum days between analysis runs.
        now: The current time to plan against.

    Returns:
        {"community": bool, "analysis": bool} — whether each task is due.
    """
    community_due = hours_since(state.get("community_last_run"), now) >= community_interval_hours
    analysis_due = hours_since(state.get("analysis_last_run"), now) >= analysis_interval_days * 24
    return {"community": community_due, "analysis": analysis_due}


def build_digest(results: list[dict]) -> str:
    """Builds a human-readable digest of what this autopilot run did.

    Args:
        results: One dict per task attempted, each with "task" (str),
            "ok" (bool) and, when ok is True, "report_path" (str or
            None); when ok is False, "error" (str).

    Returns:
        Markdown-ish digest text. Says plainly when nothing was due,
        rather than leaving that to be inferred from an empty report.
    """
    if not results:
        return "## Résumé de ce passage de l'autopilot\n\nRien n'était dû — aucune tâche lancée."

    lines = ["## Résumé de ce passage de l'autopilot\n"]
    for r in results:
        if r["ok"]:
            lines.append(f"- **{r['task']}** : exécuté. Rapport : {r.get('report_path') or '(non trouvé)'}")
        else:
            lines.append(f"- **{r['task']}** : échec — {r['error']}")
    return "\n".join(lines)


async def _run_due_tasks(plan: dict, state: dict, args: argparse.Namespace) -> list[dict]:
    """Runs whichever tasks plan_run() marked as due, updating state as it goes.

    Args:
        plan: Output of plan_run().
        state: The autopilot's state dict, mutated in place — only the
            tasks that actually succeed get their *_last_run timestamp
            updated, so a failed run is retried next time rather than
            silently treated as done.
        args: Parsed CLI arguments (lookback_hours, period, lookback_days).

    Returns:
        One result dict per task attempted, in the shape build_digest()
        expects.
    """
    results = []
    now_iso = datetime.now(timezone.utc).isoformat()

    if plan.get("community"):
        try:
            prompt = _load_prompt("community_task.md", lookback_hours=args.lookback_hours)
            await _run(prompt, report_task="community")
        except Exception as e:
            results.append({"task": "community", "ok": False, "error": f"{type(e).__name__}: {e}"})
        else:
            state["community_last_run"] = now_iso
            report_path = latest_report("community")
            results.append({"task": "community", "ok": True, "report_path": str(report_path) if report_path else None})

    if plan.get("analysis"):
        try:
            prompt = _load_prompt("analysis_task.md", period=args.period, lookback_days=args.lookback_days)
            await _run(prompt, report_task="analysis")
        except Exception as e:
            results.append({"task": "analysis", "ok": False, "error": f"{type(e).__name__}: {e}"})
        else:
            state["analysis_last_run"] = now_iso
            report_path = latest_report("analysis")
            results.append({"task": "analysis", "ok": True, "report_path": str(report_path) if report_path else None})

    return results


def main() -> None:
    """Plans, runs whatever is due, and saves a digest — meant for a single cron line."""
    load_dotenv(Path(__file__).parent / ".env")

    parser = argparse.ArgumentParser(description="Autopilot YouTube (community + analysis, cadence automatique)")
    parser.add_argument("--community-interval-hours", type=float, default=24)
    parser.add_argument("--analysis-interval-days", type=float, default=7)
    parser.add_argument("--lookback-hours", type=int, default=24)
    parser.add_argument("--period", default="7 derniers jours")
    parser.add_argument("--lookback-days", type=int, default=7)
    parser.add_argument("--force-community", action="store_true", help="Lance la tâche communauté même si elle n'est pas due")
    parser.add_argument("--force-analysis", action="store_true", help="Lance la tâche analyse même si elle n'est pas due")
    args = parser.parse_args()

    state = load_state()
    now = datetime.now(timezone.utc)
    plan = plan_run(state, args.community_interval_hours, args.analysis_interval_days, now)
    if args.force_community:
        plan["community"] = True
    if args.force_analysis:
        plan["analysis"] = True

    results = asyncio.run(_run_due_tasks(plan, state, args))
    save_state(state)

    digest = build_digest(results)
    print(digest)
    if results:
        path = save_report("autopilot_digest", "Digest autopilot YouTube", digest)
        print(f"\nDigest sauvegardé : {path}")


if __name__ == "__main__":
    main()
