"""Generate a YouTube thumbnail (1280x720) locally — no API, no network, no cost.

Fills the gap left in run_pipeline.py's upload task, which expects a
--thumbnail file to already exist. This produces one from a title and an
optional background image/colour.

Usage:
    python youtube_agent/make_thumbnail.py --title "Comment postuler en Erasmus" \
        --output thumb.png

    python youtube_agent/make_thumbnail.py --title "5 ERREURS A EVITER" \
        --background path/to/photo.jpg --output thumb.png --accent "#FF4D4D"
"""

import argparse
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

WIDTH, HEIGHT = 1280, 720
FONT_PATH = Path(__file__).parent / "assets" / "fonts" / "DejaVuSans-Bold.ttf"
DEFAULT_BG = "#1A1A2E"
DEFAULT_TEXT = "#FFFFFF"


def _fit_font(draw: ImageDraw.ImageDraw, text: str, max_width: int, max_height: int, start_size: int) -> ImageFont.FreeTypeFont:
    """Finds the largest font size whose wrapped text fits in a box.

    Args:
        draw: Drawing context used to measure text, not modified.
        text: Text to fit (will be word-wrapped as needed).
        max_width: Maximum width in pixels the wrapped lines may take.
        max_height: Maximum total height in pixels all lines may take.
        start_size: Largest font size to try; the search goes down from
            here in steps of 4 until it fits or hits the size floor (24).

    Returns:
        A tuple of (font, lines) — the chosen font and the wrapped lines
        of text that fit the box at that size.
    """
    size = start_size
    while size > 24:
        font = ImageFont.truetype(str(FONT_PATH), size)
        avg_char_w = font.getlength("M")
        wrap_width = max(1, int(max_width / max(avg_char_w * 0.62, 1)))
        lines = textwrap.wrap(text, width=wrap_width) or [text]
        line_height = font.getbbox("Mg")[3] - font.getbbox("Mg")[1]
        total_height = line_height * len(lines) * 1.25
        widest = max(draw.textlength(line, font=font) for line in lines)
        if total_height <= max_height and widest <= max_width:
            return font, lines
        size -= 4
    font = ImageFont.truetype(str(FONT_PATH), 28)
    return font, textwrap.wrap(text, width=30) or [text]


def make_thumbnail(title: str, output: Path, background: Path | None, accent: str) -> Path:
    """Renders a 1280x720 YouTube thumbnail with a title and accent bar.

    Args:
        title: Thumbnail title text; rendered in uppercase, word-wrapped
            and auto-sized to fit the frame.
        output: Path to write the PNG to; parent directories are created
            if needed.
        background: Optional background image path. If given and it
            exists, it is resized to fill the frame, darkened and
            slightly blurred for text contrast. If None or missing, a
            flat dark background color is used instead.
        accent: Hex color (e.g. "#E94560") for the left-edge accent bar.

    Returns:
        The same `output` path, after the image has been written.
    """
    if background and background.exists():
        img = Image.open(background).convert("RGB")
        img = img.resize((WIDTH, HEIGHT))
        # Darken for text contrast
        overlay = Image.new("RGB", img.size, (0, 0, 0))
        img = Image.blend(img, overlay, alpha=0.45)
        img = img.filter(ImageFilter.GaussianBlur(radius=1))
    else:
        img = Image.new("RGB", (WIDTH, HEIGHT), DEFAULT_BG)

    draw = ImageDraw.Draw(img)

    # Accent bar on the left, a simple recognizable brand mark across videos
    draw.rectangle([0, 0, 18, HEIGHT], fill=accent)

    margin_x = 70
    max_text_width = WIDTH - margin_x * 2
    max_text_height = HEIGHT - 140
    font, lines = _fit_font(draw, title.upper(), max_text_width, max_text_height, start_size=96)

    line_height = font.getbbox("Mg")[3] - font.getbbox("Mg")[1]
    total_height = line_height * len(lines) * 1.25
    y = (HEIGHT - total_height) / 2

    for line in lines:
        x = margin_x
        # Outline for readability over any background
        for dx, dy in [(-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2), (-2, 2), (2, -2)]:
            draw.text((x + dx, y + dy), line, font=font, fill="#000000")
        draw.text((x, y), line, font=font, fill=DEFAULT_TEXT)
        y += line_height * 1.25

    output.parent.mkdir(parents=True, exist_ok=True)
    img.save(output, "PNG")
    return output


def main() -> None:
    """Generates a thumbnail from CLI arguments."""
    parser = argparse.ArgumentParser(description="Generate a YouTube thumbnail locally")
    parser.add_argument("--title", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--background", type=Path, default=None)
    parser.add_argument("--accent", default="#E94560", help="Hex color for the accent bar")
    args = parser.parse_args()

    path = make_thumbnail(args.title, args.output, args.background, args.accent)
    print(f"Thumbnail written to {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
