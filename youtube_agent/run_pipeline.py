"""Entry point for the Ed YouTube pipeline: upload, community triage, analysis.

Each task is a Manus agent run with a filled-in prompt template. Credentials
and the browser connection come from environment variables (.env), never from
a shared secrets file. Run one task at a time:

    python youtube_agent/run_pipeline.py upload --video out.mp4 --title "..." \
        --description "..." --tags "a,b,c" --playlist "Season 1" \
        --thumbnail thumb.png --visibility private

    python youtube_agent/run_pipeline.py community --lookback-hours 24

    python youtube_agent/run_pipeline.py analysis --period "last 7 days" --lookback-days 7

This intentionally does not set visibility to public and does not post
community replies by itself — see the prompt templates for why.
"""

import argparse
import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv

from app.agent.manus import Manus
from app.logger import logger

from youtube_agent.report import save_report

PROMPTS_DIR = Path(__file__).parent / "prompts"
CHANNEL_NAME = os.getenv("YOUTUBE_CHANNEL_NAME", "Étudier Différemment")


def _load_prompt(name: str, **fields) -> str:
    """Loads a prompt template and fills it in.

    Args:
        name: File name of the template under prompts/ (e.g.
            "upload_task.md").
        **fields: Values to substitute into the template's placeholders,
            in addition to channel_name, which is always provided.

    Returns:
        The filled-in prompt text.
    """
    template = (PROMPTS_DIR / name).read_text(encoding="utf-8")
    return template.format(channel_name=CHANNEL_NAME, **fields)


AGENT_CREATE_TIMEOUT_SECONDS = 60


async def _run(prompt: str, report_task: str | None = None) -> str:
    """Runs one Manus agent task and optionally saves a report.

    Args:
        prompt: The filled-in task prompt to run the agent on.
        report_task: If set to "community" or "analysis", the run's full
            output is saved as a report under that task name (see
            report.py) — the report is the deliverable for those two
            tasks, since they have no side effect in YouTube Studio by
            design. Leave as None for "upload", whose side effect is the
            upload itself.

    Returns:
        The agent's full run() output (every step, not just the final
        answer).

    Raises:
        RuntimeError: If creating the agent takes longer than
            AGENT_CREATE_TIMEOUT_SECONDS — almost always means
            browser-use couldn't reach a browser over CDP (see BU_CDP_URL
            in .env). Manus.create() hangs silently otherwise, found by
            testing, not guessed; this fails loudly instead of leaving a
            cron job stuck forever.
    """
    try:
        agent = await asyncio.wait_for(
            Manus.create(), timeout=AGENT_CREATE_TIMEOUT_SECONDS
        )
    except asyncio.TimeoutError:
        raise RuntimeError(
            f"Manus agent creation hung for more than {AGENT_CREATE_TIMEOUT_SECONDS}s. "
            "This almost always means browser-use couldn't reach a browser: "
            "check BU_CDP_URL in .env and that Chrome is actually running with "
            "--remote-debugging-port open on that address."
        ) from None

    try:
        logger.warning("Running YouTube pipeline task...")
        output = await agent.run(prompt)
    finally:
        await agent.cleanup()

    # community/analysis produce no side effect in YouTube Studio by design —
    # the report file IS the deliverable a human acts on. Without this, the
    # agent's work would only exist in a terminal's scrollback.
    if report_task:
        path = save_report(report_task, prompt, output)
        logger.info(f"Report saved to {path}")

    return output


def main() -> None:
    """Parses CLI arguments, builds the right prompt, and runs the pipeline."""
    load_dotenv()

    parser = argparse.ArgumentParser(description="Ed YouTube pipeline")
    sub = parser.add_subparsers(dest="task", required=True)

    up = sub.add_parser("upload")
    up.add_argument("--video", required=True)
    up.add_argument("--title", required=True)
    up.add_argument("--description", required=True)
    up.add_argument("--tags", default="")
    up.add_argument("--playlist", default="")
    up.add_argument(
        "--thumbnail",
        default=None,
        help="Path to an existing thumbnail file. Omit to auto-generate one from --title.",
    )
    up.add_argument(
        "--thumbnail-background",
        type=Path,
        default=None,
        help="Optional background image for the auto-generated thumbnail.",
    )
    up.add_argument("--visibility", default="private", choices=["private", "unlisted", "public"])

    com = sub.add_parser("community")
    com.add_argument("--lookback-hours", type=int, default=24)

    ana = sub.add_parser("analysis")
    ana.add_argument("--period", default="last 7 days")
    ana.add_argument("--lookback-days", type=int, default=7)

    args = parser.parse_args()

    if args.task == "upload":
        thumbnail_path = args.thumbnail
        if not thumbnail_path:
            from youtube_agent.make_thumbnail import make_thumbnail

            generated = Path(args.video).with_suffix("").with_name(
                Path(args.video).stem + "_thumb.png"
            )
            make_thumbnail(args.title, generated, args.thumbnail_background, "#E94560")
            thumbnail_path = str(generated)
            logger.info(f"Auto-generated thumbnail at {thumbnail_path}")

        prompt = _load_prompt(
            "upload_task.md",
            video_path=args.video,
            title=args.title,
            description=args.description,
            tags=args.tags,
            playlist=args.playlist,
            thumbnail_path=thumbnail_path,
            visibility=args.visibility,
        )
    elif args.task == "community":
        prompt = _load_prompt("community_task.md", lookback_hours=args.lookback_hours)
    else:
        prompt = _load_prompt(
            "analysis_task.md", period=args.period, lookback_days=args.lookback_days
        )

    report_task = args.task if args.task in ("community", "analysis") else None
    asyncio.run(_run(prompt, report_task=report_task))


if __name__ == "__main__":
    main()
