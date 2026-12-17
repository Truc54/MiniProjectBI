"""Build unified 14-slide deck and sequential recording clips from slides/pages/*.html.

Usage:
    python slides/build_decks.py

Zero external dependencies (Python standard library only).
Automatically groups consecutive slides by `data-presenter` into ordered recording clips
inside `slides/decks/` and builds the complete 14-slide presentation at
`slides/slide_thuyet_trinh_nhom7.html`.
"""

import re
from itertools import groupby
from pathlib import Path

SLIDES_DIR = Path(__file__).resolve().parent
PAGES_DIR = SLIDES_DIR / "pages"
DECKS_DIR = SLIDES_DIR / "decks"
DECKS_DIR.mkdir(parents=True, exist_ok=True)

SECTION_RE = re.compile(r'<section class="slide"[\s\S]*?</section>')
PRESENTER_RE = re.compile(r'data-presenter="([^"]+)"')
ID_RE = re.compile(r'data-id="(\d+)"')

MEMBER_NAMES = {
    "truc": "Trần Lê Trung Trực (23120180)",
    "phuc": "Nguyễn Hồng Phúc (23120331)",
    "dung": "Dương Viết Dũng (23120241)",
    "loc":  "Lê Văn Lộc (23120141)",
}

DECK_TEMPLATE = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=1920, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="{prefix}shared/theme.css">
</head>
<body>
<div id="stage">

{sections}

</div>
<div id="hint"></div>
<script src="{prefix}shared/engine.js"></script>
</body>
</html>
"""


def extract_section(page_path: Path) -> tuple[str, int, str]:
    html = page_path.read_text(encoding="utf-8")
    m = SECTION_RE.search(html)
    if not m:
        raise ValueError(f'Could not find <section class="slide"> in {page_path.name}')
    sec = m.group(0)
    pm = PRESENTER_RE.search(sec)
    im = ID_RE.search(sec)
    presenter = pm.group(1).lower() if pm else "unknown"
    sid = int(im.group(1)) if im else 0
    return presenter, sid, sec


def build() -> None:
    page_files = sorted(PAGES_DIR.glob("slide_*.html"))
    if not page_files:
        raise FileNotFoundError(f"No slide_*.html files found in {PAGES_DIR}")

    records = [extract_section(pf) for pf in page_files]
    all_sections_root = [sec.replace('src="../assets/', 'src="assets/') for _, _, sec in records]

    for old in DECKS_DIR.glob("*.html"):
        old.unlink()

    # 1. Write unified full presentation
    full_path = SLIDES_DIR / "slide_thuyet_trinh_nhom7.html"
    full_path.write_text(
        DECK_TEMPLATE.format(
            title="Formula 1 BI (1950–2026) — Slide Thuyết trình · Nhóm 7 (14 Slide)",
            prefix="",
            sections="\n\n".join(all_sections_root),
        ),
        encoding="utf-8",
    )
    print(f"[OK] Full deck ({len(all_sections_root)} slides): {full_path.name}")

    # 2. Write sequential contiguous clips
    for idx, (presenter, group) in enumerate(groupby(records, key=lambda r: r[0]), start=1):
        items = list(group)
        first_id, last_id = items[0][1], items[-1][1]
        range_slug = f"slide{first_id:02d}" if first_id == last_id else f"slide{first_id:02d}_{last_id:02d}"
        range_label = f"Slide {first_id:02d}" if first_id == last_id else f"Slide {first_id:02d}–{last_id:02d}"
        display_name = MEMBER_NAMES.get(presenter, presenter)
        out_name = f"clip_{idx:02d}_{presenter}_{range_slug}.html"
        out_path = DECKS_DIR / out_name
        out_path.write_text(
            DECK_TEMPLATE.format(
                title=f"Clip {idx:02d} · {display_name} ({range_label}) — F1 BI Nhóm 7",
                prefix="../",
                sections="\n\n".join(sec for _, _, sec in items),
            ),
            encoding="utf-8",
        )
        print(f"[OK] Clip {idx:02d} ({len(items)} slides, {range_label}): decks/{out_name}")


if __name__ == "__main__":
    build()
