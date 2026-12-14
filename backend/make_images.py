#!/usr/bin/env python3
"""Generate hint images for japanese learning flashcards from the DB table `hints`.

Reads every imageable row of `hints` (joined with `words` for the label and
milestone), adds a style to its prompt, sends it to a local OpenAI-compatible
image server (e.g. llama.cpp / stable-diffusion.cpp serving FLUX.2-klein) and
saves the results as <output>/<WORD_ID>.webp (or <WORD_ID>_v2.webp ... for extra variants).

Style comparison (--compare) draws the same few words in several styles into
style-compare/<style>/<WORD_ID>.webp and writes style-compare/index.html, a grid
with one row per word and one column per style.

Setup:
    pip install openai python-dotenv pillow

Background: every prompt asks for the flashcard colour #1B2129, and each image is then
colour-shifted so its background matches it exactly (--no-match-background to skip,
--background "" for no background instruction at all).

Examples:
    python make_images.py                          # every hint, 1 variant each
    python make_images.py --milestone 1            # only words of milestone 1
    python make_images.py --milestone 1 2 3        # words of milestones 1, 2 and 3
    python make_images.py --only 1157170 1587040   # just these word ids
    python make_images.py --variants 3             # 3 variants per word
    python make_images.py --size 768x768           # other image size
    python make_images.py --overwrite              # regenerate existing files
    python make_images.py --list-styles            # show the built-in styles
    python make_images.py --style clay             # use a built-in style
    python make_images.py --style "Oil painting, thick brush strokes."   # your own style text
    python make_images.py --compare                # sample words in every built-in style
    python make_images.py --compare clay pixel     # ... only in these styles
    python make_images.py --compare --only 1580640 1259290   # ... with your own words
    python make_images.py --compare --seed 7 --output ../style-compare/seed-7  # another seed

Seeds: --compare uses seed 42 for every image so styles are compared fairly;
normal runs are random unless you pass --seed.
"""

import argparse
import base64
import html
import io
import os
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image

from pos_filter import pos_filter_sql

#DEFAULT_MODEL = "unsloth/Z-Image-Turbo-GGUF"
#DEFAULT_MODEL = "unsloth/MOSS-Image-SFT-GGUF"
#DEFAULT_MODEL = "unsloth/Qwen-Image-2.1-GGUF"
#DEFAULT_MODEL = "unsloth/Qwen-Image-2.1-Turbo-GGUF"
DEFAULT_MODEL = "unsloth/FLUX.2-klein-9B-GGUF"
DEFAULT_BASE_URL = "http://127.0.0.1:8888/v1"

# Matches --surface in frontend/src/assets/base.scss, the flashcard background.
# The styles below leave the background out, so this one applies to all of them.
CARD_COLOUR = (0x1B, 0x21, 0x29)
BACKGROUND = ("Solid flat very dark blue-grey background in the exact colour #1B2129, almost black, "
              "evenly filling the whole frame edge to edge, the subject well lit so it stands out against it.")
# The model gets close to the colour but never exact; images whose background is within
# this distance (per RGB channel) are colour-shifted so the background is exactly CARD_COLOUR.
MAX_BACKGROUND_SHIFT = 80
# Every image is saved as WebP at this quality (0-100).
WEBP_QUALITY = 80

STYLES = {
    "flat": ("Flat vector illustration, simple shapes, soft pastel colours, "
             "one clear subject, no text, no letters, "
             "no numbers, no signs, no captions."),
    "picture-book": ("Children's picture-book illustration, gouache and coloured pencil, "
                     "warm friendly characters with expressive faces and clear body language, "
                     "simple uncluttered scene, soft natural light, wordless illustration."),
    "ligne-claire": ("Single comic panel in ligne claire style, clean uniform black outlines, "
                     "flat bright colours, no shading, simple characters acting out the scene, "
                     "minimal background, wordless."),
    "clay": ("Soft 3D clay render, rounded stylised figures and objects, matte pastel materials, "
             "gentle studio lighting, shallow depth of field."),
    "ink-wash": ("Japanese ink-wash painting, expressive brush strokes, muted colours with one accent colour, "
                 "lots of empty space, simple subject, wordless."),
    "mid-century": ("Mid-century modern illustration, 1950s style, limited palette of teal, mustard and coral, "
                    "geometric stylised figures, subtle grain, wordless."),
    "anime": ("Hand-painted anime film still, lush soft watercolour backgrounds, gentle warm light, "
              "simple characters in an everyday Japanese setting, calm atmosphere, wordless."),
    "manga": ("Single full-colour manga panel, crisp expressive ink lines, vibrant cel-shaded colours "
              "with subtle screentone texture, "
              "dynamic composition, simple characters with clear emotive faces acting out the scene, "
              "speed lines for motion, wordless, no speech bubbles."),
    "isometric": ("Isometric miniature diorama, small detailed scene on a floating tile, "
                  "bright cheerful colours, soft shadows, tilt-shift look."),
    "paper-cut": ("Layered paper cut-out illustration, visible paper textures and soft drop shadows, "
                  "bold simple shapes, warm limited colours, handmade craft look, wordless."),
    "risograph": ("Risograph print illustration, two or three bold ink colours, grainy texture, "
                  "slight colour misregistration, simple stylised shapes, wordless."),
    "pixel": ("16-bit pixel art scene, crisp pixels, limited vibrant palette, "
              "small expressive characters, retro video game look, wordless."),
    "line-accent": ("Minimal continuous line drawing in thin light cream lines, "
                    "one accent colour highlighting the key element, lots of empty space, elegant and simple."),
    "cartoon": ("Cute modern cartoon illustration, rounded shapes, thick soft outlines, "
                "cheerful saturated colours, friendly characters with big expressions, wordless."),
}
DEFAULT_STYLE = "ink-wash"

# Default words for --compare: abstract verbs, a particle and two concrete things.
COMPARE_WORDS = [
    "1157170",  # する  to do
    "1587040",  # 言う  to say
    "1469800",  # の    possessive particle
    "1580640",  # 人    person
    "1410590",  # 待つ  to wait
]
# Same seed for every style in --compare, so the columns differ by style, not by luck.
COMPARE_SEED = 42

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "words.db"
IMAGE_FOLDER = ROOT / "frontend" / "public" / "hint-images"
COMPARE_FOLDER = ROOT / "style-compare"

load_dotenv(ROOT / ".env")


def load_hints(db_path: Path, milestones: list[int] | None, only: list[str] | None) -> list[tuple[str, str, str]]:
    """Return a list of (word_id, label, prompt) for imageable hints with a prompt."""
    pos_sql, params = pos_filter_sql("w")
    sql = f"""
        SELECT h.word_id, w.word, w.meanings, h.prompt
        FROM hints h
        JOIN words w ON w.id = h.word_id
        WHERE {pos_sql} AND TRIM(COALESCE(h.prompt, '')) <> ''
    """

    if milestones:
        sql += f" AND w.milestone IN ({','.join('?' * len(milestones))})"
        params.extend(milestones)
    if only:
        sql += f" AND h.word_id IN ({','.join('?' * len(only))})"
        params.extend(only)
    sql += " ORDER BY w.milestone, w.rank"

    with closing(sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)) as conn:
        rows = conn.execute(sql, params).fetchall()

    hints = []
    for word_id, word, meanings, prompt in rows:
        first_meaning = (meanings or "").split(";")[0].strip()
        hints.append((word_id, f"{word} ({first_meaning})", prompt.strip()))
    return hints


def resolve_style(value: str) -> str:
    """A built-in style name gives its text; anything else is used as the style text itself."""
    return STYLES.get(value, value)


def output_name(word_id: str, variant: int) -> str:
    return f"{word_id}.webp" if variant == 1 else f"{word_id}_v{variant}.webp"


def match_background(im: Image.Image, target: tuple[int, int, int] = CARD_COLOUR) -> tuple[Image.Image, str]:
    """Shift colours so the image's background (median of its outer edge) becomes exactly `target`.

    Per channel, values from 0 to the background are scaled to 0..target and values from the
    background to 255 are scaled to target..255, so black stays black and white stays white.
    Returns the new image (RGB) and a short note for the log.
    """
    w, h = im.size
    border = 4
    edge = ([im.getpixel((x, y)) for x in range(0, w, 2) for y in (*range(border), *range(h - border, h))]
            + [im.getpixel((x, y)) for y in range(0, h, 2) for x in (*range(border), *range(w - border, w))])
    bg = tuple(sorted(p[i] for p in edge)[len(edge) // 2] for i in range(3))  # type: ignore[index]
    shift = max(abs(bg[i] - target[i]) for i in range(3))
    found = "#{:02X}{:02X}{:02X}".format(*bg)
    if shift > MAX_BACKGROUND_SHIFT:
        return im, f"background {found} too far off, left as is"

    lut: list[int] = []
    for b, t in zip(bg, target):
        for v in range(256):
            if v <= b:
                lut.append(round(v * t / b) if b else t)
            else:
                lut.append(round(t + (v - b) * (255 - t) / (255 - b)) if b < 255 else 255)
    return im.point(lut), f"background {found} → card colour"


def generate(client: OpenAI, args, prompt: str, style: str, target: Path, line: str) -> bool | None:
    """Draw one image. Returns True if saved, False if it failed, None if skipped."""
    if target.exists() and not args.overwrite:
        print(f"{line} – skipped (exists)")
        return None
    print(f"{line} – generating...", end=" ", flush=True)
    started = time.time()
    try:
        result = client.images.generate(
            model=args.model,
            prompt=" ".join(part for part in (prompt, style, args.background) if part),
            size=args.size,
            response_format="b64_json",
            extra_body={"seed": args.seed} if args.seed is not None else None,  # Unsloth Studio extension
        )
        b64 = result.data[0].b64_json if result.data else None
        if not b64:
            raise RuntimeError("server returned no image")
        im = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
        note = "background not adjusted"
        if args.background and args.match_background:
            im, note = match_background(im)
        target.parent.mkdir(parents=True, exist_ok=True)
        im.save(target, format="WEBP", quality=WEBP_QUALITY)
        print(f"saved {target} ({time.time() - started:.0f}s, {note})")
        return True
    except Exception as exc:  # keep going with the remaining hints
        print(f"FAILED: {exc}")
        return False


def write_compare_page(out_dir: Path, hints: list[tuple[str, str, str]]) -> Path:
    """Grid of every built-in style that has images for these words (also from earlier runs)."""
    styles = [s for s in STYLES if any((out_dir / s / output_name(w, 1)).exists() for w, _, _ in hints)]
    head = "".join(f'<th title="{html.escape(STYLES[s])}">{html.escape(s)}</th>' for s in styles)
    rows = []
    for word_id, label, prompt in hints:
        cells = []
        for s in styles:
            name = output_name(word_id, 1)
            cells.append(f'<td><a href="{s}/{name}"><img src="{s}/{name}" alt="{html.escape(s)}"></a></td>'
                         if (out_dir / s / name).exists() else "<td class=missing>–</td>")
        rows.append(f'<tr><th class=word>{html.escape(label)}<small>{html.escape(prompt)}</small></th>{"".join(cells)}</tr>')

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Hint image styles</title>
<style>
  /* same colours as the app (frontend/src/assets/base.scss) to judge how images sit on a card */
  body {{ font-family: system-ui, sans-serif; margin: 1rem; background: #12161B; color: #e6e9ee; }}
  table {{ border-collapse: separate; border-spacing: 8px; }}
  th, td {{ padding: 16px; vertical-align: top; }}
  td {{ background: #1B2129; border: 1px solid #2A323D; border-radius: 12px; }}
  thead th {{ position: sticky; top: 0; background: #12161B; cursor: help; }}
  th.word {{ text-align: left; width: 14rem; font-size: 1.1rem; }}
  th.word small {{ display: block; font-weight: normal; font-size: .75rem; color: #8b95a3; margin-top: .4rem; }}
  img {{ width: 220px; display: block; }}
  td.missing {{ color: #5b6573; text-align: center; }}
</style></head><body>
<h1>Hint image styles</h1>
<p>Hover a style name to see its full text. Click an image for full size.</p>
<table><thead><tr><th></th>{head}</tr></thead><tbody>
{chr(10).join(rows)}
</tbody></table></body></html>
"""
    page_path = out_dir / "index.html"
    page_path.write_text(page, encoding="utf-8")
    return page_path


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]  # Japanese labels on a cp1250 console
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", default=DB_PATH, help=f"SQLite database (default: {DB_PATH})")
    parser.add_argument("--output", help=f"output folder (default: {IMAGE_FOLDER}, with --compare: {COMPARE_FOLDER})")
    parser.add_argument("--milestone", type=int, nargs="+", metavar="N", help="only words of these milestones")
    parser.add_argument("--only", nargs="+", metavar="WORD_ID", help="only these word ids")
    parser.add_argument("--variants", type=int, default=1, help="images per word (default: 1, ignored with --compare)")
    parser.add_argument("--size", default="512x512", help="image size WxH (default: 512x512)")
    parser.add_argument("--style", default=DEFAULT_STYLE,
                        help=f"built-in style name or your own style text (default: {DEFAULT_STYLE}); '' for none")
    parser.add_argument("--background", default=BACKGROUND,
                        help="background text added after the style (default: dark #1B2129 like the cards); '' for none")
    parser.add_argument("--no-match-background", dest="match_background", action="store_false",
                        help="keep the background colour exactly as the model drew it")
    parser.add_argument("--list-styles", action="store_true", help="print the built-in styles and exit")
    parser.add_argument("--compare", nargs="*", metavar="STYLE",
                        help="draw sample words in these built-in styles (all if none given) side by side")
    parser.add_argument("--seed", type=int,
                        help=f"seed for repeatable images (default: random, with --compare: {COMPARE_SEED})")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--overwrite", action="store_true", help="regenerate files that already exist")
    args = parser.parse_args()

    if args.list_styles:
        for name, text in STYLES.items():
            print(f"{name}{' (default)' if name == DEFAULT_STYLE else ''}\n    {text}")
        return 0

    compare = args.compare is not None
    compare_styles: list[str] = []
    if compare:
        compare_styles = args.compare or list(STYLES)
        unknown = [s for s in compare_styles if s not in STYLES]
        if unknown:
            print(f"Unknown styles: {', '.join(unknown)}. Known: {', '.join(STYLES)}", file=sys.stderr)
            return 1
        if args.seed is None:
            args.seed = COMPARE_SEED

    db_path = Path(args.db)
    if not db_path.exists():
        print(f"Database not found: {db_path}", file=sys.stderr)
        return 1

    only = args.only
    if compare and not only and args.milestone is None:
        only = COMPARE_WORDS
    hints = load_hints(db_path, args.milestone, only)
    if only:
        missing = set(only) - {h[0] for h in hints}
        if missing:
            print(f"No imageable hint for: {', '.join(sorted(missing))}", file=sys.stderr)
    if not hints:
        print("No prompts to run.", file=sys.stderr)
        return 1

    out_dir = Path(args.output or (COMPARE_FOLDER if compare else IMAGE_FOLDER))
    out_dir.mkdir(parents=True, exist_ok=True)

    client = OpenAI(base_url=args.base_url, api_key=os.environ.get("OPENAI_API_KEY", ""))  # local server, key needed

    if compare:
        jobs = [(word_id, label, prompt, STYLES[s], out_dir / s / output_name(word_id, 1), f" [{s}]")
                for s in compare_styles for word_id, label, prompt in hints]
    else:
        style = resolve_style(args.style)
        jobs = [(word_id, label, prompt, style, out_dir / output_name(word_id, v),
                 f" (v{v})" if args.variants > 1 else "")
                for word_id, label, prompt in hints for v in range(1, args.variants + 1)]

    total, failed = len(jobs), 0
    for n, (word_id, label, prompt, style, target, suffix) in enumerate(jobs, 1):
        if generate(client, args, prompt, style, target, f"[{n}/{total}] {word_id} {label}{suffix}") is False:
            failed += 1

    print(f"\nFinished. {total - failed} ok, {failed} failed. Output: {out_dir.resolve()}")
    if compare:
        print(f"Side-by-side page: {write_compare_page(out_dir, hints).resolve()}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
