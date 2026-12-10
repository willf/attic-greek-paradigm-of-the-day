"""Typeset the collection and build a static site for a root or project URL."""

import argparse
import json
import os
from functools import lru_cache
from html import escape
from pathlib import Path
from shutil import copyfile
from urllib.parse import urlsplit

from PIL import Image, ImageDraw, ImageFont

from paradigms import EPOCH, PARADIGMS, SITE_NAME, TIME_ZONE


HERE = Path(__file__).resolve().parent
INK = "#202c26"
GREEN = "#284b3d"
LABEL = "#43564c"
HERO = "#e5ece2"
PAPER = "#fbfbf5"
RULE = "#c8d1c7"

MAC_FONTS = Path("/System/Library/Fonts/Supplemental")
LINUX_FONTS = Path("/usr/share/fonts/truetype/liberation")
LINUX_FONTS_2 = Path("/usr/share/fonts/truetype/liberation2")
FONT_DIR = HERE / "fonts"
FONT_FILES = {
    "greek": ("GREEK_FONT", FONT_DIR / "Gentium-Regular.ttf"),
    "sans": ("SANS_FONT", LINUX_FONTS / "LiberationSans-Regular.ttf",
             LINUX_FONTS_2 / "LiberationSans-Regular.ttf", MAC_FONTS / "Arial.ttf"),
    "bold": ("BOLD_FONT", LINUX_FONTS / "LiberationSans-Bold.ttf",
             LINUX_FONTS_2 / "LiberationSans-Bold.ttf", MAC_FONTS / "Arial Bold.ttf"),
}


@lru_cache(maxsize=None)
def font(face, size):
    variable, *candidates = FONT_FILES[face]
    path = os.environ.get(variable) or next((path for path in candidates if path.is_file()), None)
    if path is None:
        raise ValueError(f"Set {variable} to the path of a font file.")
    return ImageFont.truetype(str(path), size)


def text_face(text, default):
    return "greek" if any("\u0370" <= char <= "\u03ff" or "\u1f00" <= char <= "\u1fff"
                          for char in text) else default


def wrap(value, face, size, width):
    lines = []
    rest = ""
    measure = font(face, size).getlength
    for word in value.split():
        line = f"{rest} {word}".strip()
        if rest and measure(line) > width:
            lines.append(rest)
            rest = word
        else:
            rest = line
    return [*lines, rest]


def write(draw, position, value, face, size, width, fill=INK):
    nominal = font(face, size).getlength(value)
    if nominal > width:
        size = int(size * width / nominal)
    draw.text(position, value, font=font(face, size), fill=fill, anchor="lm")


def draw_table(draw, table, padding, y, width, mobile=False, limit=None):
    label_width = int(width * (0.25 if len(table.columns) > 1 else 0.31))
    column_width = (width - label_width) / len(table.columns)
    heading_size = 25 if mobile else 24
    form_size = 39 if mobile else 36
    if draw:
        write(draw, (padding, y + 18), table.title, text_face(table.title, "bold"),
              29, width, GREEN)
    y += 39

    headings = [(text_face(name, "bold"), name) for name in table.columns]
    header_lines = [wrap(name, face, heading_size, column_width - 12) for face, name in headings]
    for i, ((face, _), lines) in enumerate(zip(headings, header_lines, strict=True)):
        if draw:
            for j, line in enumerate(lines):
                write(draw, (padding + label_width + column_width * i, y + 15 + j * 28),
                      line, face, heading_size, column_width - 12, GREEN)
    y += max(map(len, header_lines)) * 28 + 12
    if draw:
        draw.line((padding, y, padding + width, y), fill=GREEN, width=2)

    for label, *forms in table.rows[:limit]:
        label_lines = wrap(label, "sans", 24, label_width - 12)
        form_lines = [wrap(value, "greek", form_size, column_width - 12) for value in forms]
        row_height = max(55, 13 + 28 * len(label_lines), 16 + 44 * max(map(len, form_lines)))
        if draw:
            for j, line in enumerate(label_lines):
                write(draw, (padding, y + row_height / 2 + (j - (len(label_lines) - 1) / 2) * 28),
                      line, "sans", 24, label_width - 12, LABEL)
            for i, lines in enumerate(form_lines):
                for j, line in enumerate(lines):
                    write(draw, (padding + label_width + column_width * i,
                                 y + row_height / 2 + (j - (len(lines) - 1) / 2) * 44),
                          line, "greek", form_size, column_width - 12)
        y += row_height
        if draw:
            draw.line((padding, y, padding + width, y), fill=RULE, width=1)
    return y


def render(entry, directory, variant):
    mobile = variant == "mobile"
    social = variant == "social"
    width, padding = (700, 34) if mobile else (1200, 64)
    content_width = width - 2 * padding
    pattern_size = 30
    pattern_face = text_face(entry.pattern, "sans")
    pattern_lines = wrap(entry.pattern, pattern_face, pattern_size, content_width)
    hero_height = 179 + len(pattern_lines) * 36
    tables = entry.tables[:1] if social else entry.tables
    limit = 3 if social else None

    def grids(draw):
        y = hero_height + 25
        for table in tables:
            y = draw_table(draw, table, padding, y, content_width, mobile, limit) + 32
        return y

    measured_height = grids(None)
    height = max(measured_height, 630) if social else measured_height
    image = Image.new("RGB", (width, height), PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, hero_height), fill=HERO)
    draw.line((0, hero_height, width, hero_height), fill=RULE, width=2)
    write(draw, (padding, 42), SITE_NAME if social else entry.kind.upper(), "bold", 24, content_width, GREEN)
    write(draw, (padding, 113), entry.lemma, "greek", 90, content_width, GREEN)
    for i, line in enumerate(pattern_lines):
        write(draw, (padding, 173 + i * 36), line, pattern_face, pattern_size, content_width, LABEL)
    end = grids(draw)
    if social:
        note_y = min(end - 12, height - 17)
        write(draw, (padding, note_y), "Full paradigm on the site", "sans", 22, content_width, LABEL)
        if height > 630:
            scaled_width = round(width * 630 / height)
            card = Image.new("RGB", (1200, 630), PAPER)
            card.paste(image.resize((scaled_width, 630), Image.Resampling.LANCZOS),
                       ((1200 - scaled_width) // 2, 0))
            image = card

    filename = f"{entry.slug}-{variant}.png"
    image.save(directory / filename, optimize=True)
    return filename, image.size


def transcript(entry):
    sections = []
    for table in entry.tables:
        heads = "".join(f'<th scope="col">{escape(column)}</th>' for column in table.columns)
        rows = []
        for label, *forms in table.rows:
            cells = "".join(f'<td lang="grc">{escape(form)}</td>' if form != "—" else
                            '<td>Not given</td>' for form in forms)
            rows.append(f'<tr><th scope="row">{escape(label)}</th>{cells}</tr>')
        sections.append(f'<table><caption>{escape(table.title)}</caption>'
                        f'<thead><tr><th scope="col">Form</th>{heads}</tr></thead>'
                        f'<tbody>{"".join(rows)}</tbody></table>')
    return "".join(sections)


def document(title, content, head, attributes, prefix):
    return f'''<!doctype html>
<html lang="en"{attributes}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<link rel="stylesheet" href="{prefix}/style.css">
<script src="{prefix}/today.js" defer></script>
{head}
</head>
<body>
<div class="edition">
  <header class="masthead"><p class="name">{SITE_NAME}</p><time></time></header>
  {content}
  <p id="status" hidden></p>
  <noscript><p>Enable JavaScript to resolve a date.</p></noscript>
</div>
</body>
</html>
'''


def date_attributes(mode, prefix, entry=None):
    slugs = " ".join(e.slug for e in PARADIGMS)
    return (f' data-date-route="{mode}" data-epoch="{EPOCH}" data-time-zone="{TIME_ZONE}"'
            f' data-base-path="{escape(prefix)}" data-paradigms="{slugs}"'
            + (f' data-paradigm="{entry.slug}"' if entry else ""))


def page(entry, images, base, prefix):
    title = f"{entry.lemma} · {SITE_NAME}"
    description = f"{entry.pattern}. {entry.kind} paradigm."
    social_file, (social_width, social_height) = images["social"]
    alt = f"{entry.lemma}. {entry.pattern}. Excerpt of the paradigm."
    metadata = {
        "og:type": "website", "og:site_name": SITE_NAME, "og:title": title,
        "og:description": description, "og:image": f"{base}/images/{social_file}",
        "og:image:type": "image/png", "og:image:width": str(social_width),
        "og:image:height": str(social_height), "og:image:alt": alt,
    }
    head = "\n".join(f'<meta property="{key}" content="{escape(value)}">' for key, value in metadata.items())
    head += f'\n<meta name="description" content="{escape(description)}">'
    desktop_file, (width, height) = images["desktop"]
    mobile_file, (mwidth, mheight) = images["mobile"]
    content = f'''<div data-paradigm-content>
  <main>
    <div class="sr-only">
      <h1 lang="grc">{escape(entry.lemma)}</h1>
      <p>{entry.kind}. {escape(entry.pattern)}.</p>
      {transcript(entry)}
    </div>
    <figure class="card" aria-hidden="true">
      <picture>
        <source media="(max-width: 38rem)" srcset="{prefix}/images/{mobile_file}" width="{mwidth}" height="{mheight}">
        <img src="{prefix}/images/{desktop_file}" width="{width}" height="{height}" alt="">
      </picture>
    </figure>
  </main>
  <footer>Forms from Donald J. Mastronarde’s <a href="{entry.reference}">AtticGreek.org paradigms</a>.</footer>
</div>'''
    record = {"slug": entry.slug, "lemma": entry.lemma, "pattern": entry.pattern,
              "title": title, "description": description, "image": f"images/{social_file}"}
    return document(title, content, head, date_attributes("paradigm", prefix, entry), prefix), record


def build(base, output):
    prefix = urlsplit(base).path
    images = output / "images"
    images.mkdir(parents=True, exist_ok=True)
    for filename in ("style.css", "today.js"):
        copyfile(HERE / filename, output / filename)

    editions = []
    for entry in PARADIGMS:
        cards = {variant: render(entry, images, variant) for variant in ("desktop", "mobile", "social")}
        edition, record = page(entry, cards, base, prefix)
        folder = output / "paradigm" / entry.slug
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "index.html").write_text(edition, encoding="utf-8")
        editions.append(record)

    for filename, mode in (("index.html", "home"), ("404.html", "fallback")):
        shell = document(SITE_NAME, "", "", date_attributes(mode, prefix), prefix)
        (output / filename).write_text(shell, encoding="utf-8")
    rotation = {"epoch": EPOCH.isoformat(), "timezone": TIME_ZONE, "paradigms": editions}
    (output / "rotation.json").write_text(json.dumps(rotation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / ".nojekyll").touch()
    print(f"Built {len(editions)} paradigms and {len(editions) * 3} PNGs in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True, help="Public URL including any repository path")
    parser.add_argument("--output", type=Path, default=HERE / "dist")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    url = urlsplit(base)
    if url.scheme not in ("http", "https") or not url.hostname or url.query or url.fragment or url.username:
        parser.error("--base-url must be an HTTP(S) URL with no credentials, query, or fragment")
    build(base, args.output)
