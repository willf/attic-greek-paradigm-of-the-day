"""Build static dated pages and their readable, pre-rendered paradigm cards."""

import argparse
import os
from datetime import date, timedelta
from functools import lru_cache
from html import escape
from pathlib import Path
from shutil import copyfile
from urllib.parse import urlsplit

from PIL import Image, ImageDraw, ImageFont

from paradigms import BERKELEY_PAGES, PARADIGMS


HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"
SITE_NAME = "Attic Greek Paradigm of the Day"
EPOCH = date(2026, 12, 10)
PUBLISHED_THROUGH = date(2031, 12, 31)

INK = "#202c26"
GREEN = "#284b3d"
LABEL = "#43564c"
HERO = "#e5ece2"
PAPER = "#fbfbf5"
RULE = "#c8d1c7"

SYSTEM_FONTS = Path("/System/Library/Fonts/Supplemental")
USER_FONTS = Path.home() / "Library/Fonts"
FONT_FILES = {
    "greek": ("GREEK_FONT", USER_FONTS / "GentiumPlus-Regular.ttf", SYSTEM_FONTS / "Palatino.ttc"),
    "italic": ("ITALIC_FONT", USER_FONTS / "GentiumPlus-Italic.ttf", SYSTEM_FONTS / "Georgia Italic.ttf"),
    "sans": ("SANS_FONT", SYSTEM_FONTS / "Arial.ttf"),
    "bold": ("BOLD_FONT", SYSTEM_FONTS / "Arial Bold.ttf"),
}


@lru_cache(maxsize=None)
def font(face, size):
    variable, *candidates = FONT_FILES[face]
    path = os.environ.get(variable) or next((path for path in candidates if path.is_file()), None)
    if path is None:
        raise ValueError(f"Set {variable} to the path of a font file.")
    return ImageFont.truetype(str(path), size)


def check_greek_font():
    greek = font("greek", 40)
    missing = bytes(greek.getmask("\u0378"))
    forms = {entry.lemma for entry in PARADIGMS}
    forms.update(form for entry in PARADIGMS for table in entry.tables
                 for _, *row in table.rows for form in row)
    unsupported = {letter for form in forms for letter in form if bytes(greek.getmask(letter)) == missing}
    if unsupported:
        raise ValueError(f"GREEK_FONT is missing these characters: {''.join(sorted(unsupported))}")


def write(draw, xy, value, face, size, fill=INK, width=None):
    if width is not None:
        nominal_width = font(face, size).getlength(value)
        if nominal_width > width:
            size = int(size * width / nominal_width)
    draw.text(xy, value, font=font(face, size), fill=fill, anchor="lm")


def header(draw, entry, width, height, padding, compact, social=False):
    draw.rectangle((0, 0, width, height), fill=HERO)
    draw.line((0, height, width, height), fill=RULE, width=2)
    if social:
        write(draw, (padding, 40), SITE_NAME, "bold", 24, GREEN)
    else:
        write(draw, (padding, 45), entry.kind.upper(), "bold", 22, GREEN)

    write(draw, (padding, 121 if social else 120), entry.lemma, "greek",
          90 if social else 94, GREEN, width - 2 * padding)
    write(draw, (padding, 182 if compact else 184), entry.gloss, "italic", 34 if compact else 36)

    pattern_x = padding
    pattern_y = height - 35
    if not compact:
        pattern_x = width - padding - font("sans", 25).getlength(entry.pattern)
        pattern_y = 184
    write(draw, (pattern_x, pattern_y), entry.pattern, "sans", 25, LABEL)


def draw_table(draw, table, x, y, width, row_height, compact, caption):
    label_width = round(width * (0.27 if caption or compact else 0.35))
    col_width = (width - label_width) / len(table.columns)
    label_size = 25 if compact else 24
    greek_size = 39 if compact else 37

    if caption:
        write(draw, (x, y + 20), table.title, "bold", 28, GREEN)
        y += 45
    else:
        write(draw, (x, y + 21), table.title.upper(), "bold", label_size - 3, LABEL)

    for index, column in enumerate(table.columns):
        write(draw, (x + label_width + col_width * index, y + 21), column.upper(),
              "bold", label_size - 3, GREEN, col_width - 10)

    y += 45
    draw.line((x, y, x + width, y), fill=GREEN, width=2)
    for label, *forms in table.rows:
        middle = y + row_height / 2
        write(draw, (x, middle), label, "sans", label_size, LABEL, label_width - 13)
        for index, form in enumerate(forms):
            write(draw, (x + label_width + col_width * index, middle), form,
                  "greek", greek_size, width=col_width - 9)
        y += row_height
        draw.line((x, y, x + width, y), fill=RULE, width=1)
    return y


def render(entry, assets, variant):
    compact = variant == "mobile"
    social = variant == "social"
    width = 700 if compact else 1200
    padding = 35 if compact else 64
    hero_height = 261 if compact else 231
    tables = entry.tables[:1] if social else entry.tables
    caption = len(entry.tables) > 1
    row_height = 58
    if social:
        row_height = 48 if caption else 300 // len(tables[0].rows)
    gap = 29
    first_table = hero_height + 26
    height = first_table + sum(45 * (1 + caption) + row_height * len(table.rows)
                               for table in tables) + gap * (len(tables) - 1) + 36
    image = Image.new("RGB", (width, 630 if social else height), PAPER)
    draw = ImageDraw.Draw(image)
    header(draw, entry, width, hero_height, padding, compact, social)

    y = first_table
    for table in tables:
        y = draw_table(draw, table, padding, y, width - 2 * padding, row_height, compact, caption) + gap

    # The social card shows the first table for paradigms with separate number tables.
    if social and caption:
        write(draw, (padding, 609), "Full paradigm on the site", "sans", 22, LABEL)
    filename = f"{entry.slug}-{variant}.png"
    image.save(assets / filename, optimize=True)
    return filename, image.size


def document(title, body, *, extra_head="", attributes=""):
    return f'''<!doctype html>
<html lang="en"{attributes}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<link rel="stylesheet" href="/style.css">
{extra_head}
</head>
<body>
<div class="edition">
{body}
</div>
</body>
</html>
'''


def masthead(day=None, dynamic=False):
    stamp = f'<time datetime="{day}">{day:%B} {day.day}, {day.year}</time>' if day else ""
    if dynamic:
        stamp = '<time></time>'
    return f'<header class="masthead"><p class="name">{SITE_NAME}</p>{stamp}</header>'


def date_route(mode):
    slugs = " ".join(entry.slug for entry in PARADIGMS)
    return (f' data-date-route="{mode}" data-epoch="{EPOCH}"'
            f' data-published-through="{PUBLISHED_THROUGH}" data-paradigms="{escape(slugs)}"')


def transcript(entry):
    sections = []
    for table in entry.tables:
        heads = "".join(f'<th scope="col">{escape(column)}</th>' for column in table.columns)
        rows = []
        for label, *forms in table.rows:
            cells = "".join(f'<td lang="grc">{escape(form)}</td>' if form != "—" else
                            '<td>Not applicable</td>' for form in forms)
            rows.append(f'<tr><th scope="row">{escape(label)}</th>{cells}</tr>')
        sections.append(f'<table><caption>{escape(table.title)}</caption>'
                        f'<thead><tr><th scope="col">Form</th>{heads}</tr></thead>'
                        f'<tbody>{"".join(rows)}</tbody></table>')
    return "".join(sections)


def day_page(day, entry, images, origin):
    title = f"{entry.lemma} · {SITE_NAME}"
    description = f"{entry.lemma} ({entry.gloss}) · {entry.pattern}."
    if day:
        description += f" {day:%B} {day.day}, {day.year}."
    social_name, (social_width, social_height) = images["social"]
    scope = "singular forms" if len(entry.tables) > 1 else "paradigm"
    metadata = {
        "og:type": "website", "og:site_name": SITE_NAME, "og:title": title,
        "og:description": description,
        "og:image": f"{origin}/images/{social_name}", "og:image:type": "image/png",
        "og:image:width": str(social_width), "og:image:height": str(social_height),
        "og:image:alt": f"{entry.lemma}, {entry.gloss}. {entry.pattern}, {scope}.",
    }
    if day:
        metadata["og:url"] = f"{origin}/{day}/"
    head = "\n".join(f'<meta property="{key}" content="{escape(value)}">'
                     for key, value in metadata.items())
    head += f'\n<meta name="description" content="{escape(description)}">'
    attributes = ""
    if day:
        head += f'\n<link rel="canonical" href="{escape(metadata["og:url"])}">'
    else:
        head += '\n<script src="/today.js" defer></script>'
        attributes = date_route("paradigm") + f' data-paradigm="{escape(entry.slug)}"'

    desktop_name, (width, height) = images["desktop"]
    mobile_name, (mobile_width, mobile_height) = images["mobile"]
    reference = f"https://atticgreek.org/paradigms/paradigms{entry.collection}.html"
    berkeley = ("https://ucbclassics.dreamhosters.com/ancgreek/paradigmsU/"
                f"paradigmtables{BERKELEY_PAGES[entry.collection]}BOM.html")
    content_start = '<div data-paradigm-content>' if day is None else ''
    content_end = '</div><p id="status"></p>' if day is None else ''
    body = f'''{masthead(day, dynamic=day is None)}
{content_start}<main>
  <div class="sr-only">
    <h1 lang="grc">{escape(entry.lemma)}</h1>
    <p>{escape(entry.gloss)}. {entry.kind}. {escape(entry.pattern)}.</p>
    {transcript(entry)}
  </div>
  <figure class="card" aria-hidden="true">
    <picture>
      <source media="(max-width: 38rem)" srcset="/images/{mobile_name}" width="{mobile_width}" height="{mobile_height}">
      <img src="/images/{desktop_name}" width="{width}" height="{height}" alt="">
    </picture>
  </figure>
</main>
<footer>Donald J. Mastronarde’s paradigms at <a href="{reference}">AtticGreek.org</a> and <a href="{berkeley}">Berkeley</a>.</footer>{content_end}'''
    return document(title, body, extra_head=head, attributes=attributes)


def build(origin):
    check_greek_font()
    images = DIST / "images"
    images.mkdir(parents=True, exist_ok=True)
    for path in ("style.css", "today.js"):
        copyfile(HERE / path, DIST / path)

    cards = [{variant: render(entry, images, variant) for variant in ("desktop", "mobile", "social")}
             for entry in PARADIGMS]
    # Retain the date-only URLs already published with their own metadata.
    for offset in range((PUBLISHED_THROUGH - EPOCH).days + 1):
        day = EPOCH + timedelta(days=offset)
        index = offset % len(PARADIGMS)
        directory = DIST / day.isoformat()
        directory.mkdir(exist_ok=True)
        (directory / "index.html").write_text(day_page(day, PARADIGMS[index], cards[index], origin), encoding="utf-8")

    for entry, entry_images in zip(PARADIGMS, cards, strict=True):
        directory = DIST / "paradigm" / entry.slug
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "index.html").write_text(day_page(None, entry, entry_images, origin), encoding="utf-8")

    home = document(SITE_NAME, f'''{masthead()}
<main>
  <p id="status">Opening today’s paradigm…</p>
  <noscript><p>Enable JavaScript to open today’s paradigm automatically.</p></noscript>
</main>''', extra_head='<script src="/today.js" defer></script>', attributes=date_route("home"))
    (DIST / "index.html").write_text(home, encoding="utf-8")
    fallback = document(SITE_NAME, f'''{masthead()}
<main><p id="status">There is no paradigm for this date.</p></main>''',
        extra_head='<script src="/today.js" defer></script>', attributes=date_route("fallback"))
    (DIST / "404.html").write_text(fallback, encoding="utf-8")
    print(f"Built {len(cards)} recurring paradigms, {(PUBLISHED_THROUGH - EPOCH).days + 1} original editions,"
          f" and {len(cards) * 3} PNG images in {DIST}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True, help="Website origin used for share cards")
    options = parser.parse_args()
    origin = urlsplit(options.origin)
    if (origin.scheme not in ("http", "https") or not origin.netloc or origin.path not in ("", "/")
            or origin.query or origin.fragment):
        parser.error("--origin must be a complete origin with no path, query, or fragment")
    build(options.origin.rstrip("/"))
