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
SOCIAL_SIZE = (1200, 630)
POST_HEIGHT = 2000
TABLE_GAP = 27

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


@lru_cache(maxsize=8192)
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


def draw_table(draw, table, padding, y, width, mobile=False):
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

    for label, *forms in table.rows:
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


def header(entry, draw, width, padding):
    content_width = width - 2 * padding
    pattern_size = 28
    pattern_face = text_face(entry.pattern, "sans")
    pattern_width = font(pattern_face, pattern_size).getlength(entry.pattern)
    lemma_width = font("greek", 65).getlength(entry.lemma)
    inline = width >= 900 and lemma_width + pattern_width + 40 <= content_width
    pattern_lines = [entry.pattern] if inline else wrap(entry.pattern, pattern_face, pattern_size, content_width)
    height = 96 if inline else 94 + len(pattern_lines) * 34
    if draw:
        draw.rectangle((0, 0, width, height), fill=HERO)
        draw.line((0, height, width, height), fill=RULE, width=2)
        write(draw, (padding, 42), entry.lemma, "greek", 65, content_width, GREEN)
        pattern_x = width - padding - pattern_width if inline else padding
        pattern_y = 48 if inline else 92
        for i, line in enumerate(pattern_lines):
            write(draw, (pattern_x, pattern_y + i * 34), line, pattern_face, pattern_size, content_width, LABEL)
    return height


def grid(entry, columns, draw, column_width, padding, mobile=False):
    width = 2 * padding + len(columns) * column_width + (len(columns) - 1) * padding
    top = header(entry, draw, width, padding) + 19
    height = top
    for index, tables in enumerate(columns):
        y = top
        x = padding + index * (column_width + padding)
        for table in tables:
            y = draw_table(draw, table, x, y, column_width, mobile) + TABLE_GAP
        height = max(height, y)
    return width, height


def save_image(entry, directory, variant, image):
    filename = f"{entry.slug}-{variant}.png"
    image.save(directory / filename, optimize=True)
    return filename, image.size


def render(entry, directory, variant, tables=None):
    mobile = variant == "mobile"
    width, padding = (700, 34) if mobile else (1200, 64)
    columns = (entry.tables if tables is None else tables,)
    column_width = width - 2 * padding
    size = grid(entry, columns, None, column_width, padding, mobile)
    image = Image.new("RGB", size, PAPER)
    grid(entry, columns, ImageDraw.Draw(image), column_width, padding, mobile)
    return save_image(entry, directory, variant, image)


def social_layout(entry):
    # Keep whole tables together and choose the layout that needs the least shrinking.
    best = None
    best_scale = 0
    padding = 32
    for count in range(1, min(4, len(entry.tables)) + 1):
        per_column, extra = divmod(len(entry.tables), count)
        columns = []
        start = 0
        for index in range(count):
            end = start + per_column + (index < extra)
            columns.append(entry.tables[start:end])
            start = end
        for column_width in (max(360, (SOCIAL_SIZE[0] - (count + 1) * padding) // count), 520, 760):
            width, height = grid(entry, columns, None, column_width, padding)
            scale = min(SOCIAL_SIZE[0] / width, SOCIAL_SIZE[1] / height)
            if scale > best_scale:
                best = (columns, column_width, padding, (width, height))
                best_scale = scale
    return best


def render_social(entry, directory):
    columns, column_width, padding, size = social_layout(entry)
    image = Image.new("RGB", size, PAPER)
    grid(entry, columns, ImageDraw.Draw(image), column_width, padding)
    scale = min(SOCIAL_SIZE[0] / image.width, SOCIAL_SIZE[1] / image.height)
    scaled = round(image.width * scale), round(image.height * scale)
    image = image.resize(scaled, Image.Resampling.LANCZOS)
    card = Image.new("RGB", SOCIAL_SIZE, PAPER)
    card.paste(image, ((card.width - image.width) // 2, 0))
    return save_image(entry, directory, "social-full", card)


def post_images(entry, directory, desktop):
    _, (_, height) = desktop
    if height <= POST_HEIGHT:
        files = [desktop]
    else:
        width, padding = 1200, 64
        column_width = width - 2 * padding
        top = header(entry, None, width, padding) + 19
        used = top
        sheets = [[]]
        for table in entry.tables:
            span = draw_table(None, table, padding, 0, column_width) + TABLE_GAP
            if used + span > POST_HEIGHT:
                sheets.append([])
                used = top
            sheets[-1].append(table)
            used += span
        if len(sheets) > 4 or any(not sheet for sheet in sheets):
            raise ValueError(f"{entry.slug} does not fit in four Bluesky images.")
        files = [render(entry, directory, f"post-{number}", tables)
                 for number, tables in enumerate(sheets, start=1)]

    photos = []
    for number, (filename, (width, height)) in enumerate(files, start=1):
        if height > POST_HEIGHT or (directory / filename).stat().st_size > 2_000_000:
            raise ValueError(f"{filename} exceeds the Bluesky image limits.")
        title = f"{entry.lemma}. {entry.pattern}."
        scope = f"Part {number} of {len(files)}." if len(files) > 1 else "Complete paradigm."
        photos.append({"path": f"images/{filename}", "width": width, "height": height,
                       "alt": f"{title} {scope} The linked page has a text transcription."})
    return photos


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
    alt = f"{entry.lemma}. {entry.pattern}. Complete paradigm."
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
        cards = {variant: render(entry, images, variant) for variant in ("desktop", "mobile")}
        cards["social"] = render_social(entry, images)
        edition, record = page(entry, cards, base, prefix)
        record["post_images"] = post_images(entry, images, cards["desktop"])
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
    print(f"Built {len(editions)} paradigms in {output}")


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
