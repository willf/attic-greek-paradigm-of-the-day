"""Normalize the six AtticGreek.org paradigm pages from local HTML files."""

import argparse
import json
import re
import unicodedata
from pathlib import Path

from lxml import html


KINDS = {"Nouns": "Noun", "Adjectives": "Adjective", "Pronouns": "Pronoun",
         "Verbs1": "Verb", "Verbs2": "Verb", "Verbs3": "Verb"}
NUMBERS = {"sing.": "Singular", "s.": "Singular", "pl.": "Plural", "dual": "Dual", "d.": "Dual"}
CASES = {"nom.": "Nominative", "gen.": "Genitive", "dat.": "Dative", "acc.": "Accusative",
         "voc.": "Vocative", "n.v.": "Nom. / Voc.", "n.a.": "Nom. / Acc."}
PERSONS = {"1": "First person", "2": "Second person", "3": "Third person"}
LABELS = {"masc.": "Masculine", "fem.": "Feminine", "neuter": "Neuter",
          "masc./fem.": "Masc. / Fem.", "inf.": "Infinitive", "part.": "Participle"}


def clean(value):
    return unicodedata.normalize("NFC", " ".join(value.split()))


def read_rows(element):
    result = []
    for row in element.xpath("./tr|./tbody/tr|./thead/tr"):
        cells = [clean(cell.text_content()) for cell in row.xpath("./th|./td")]
        if any(cells):
            result.append(cells)
    return result


def form(value):
    value = re.sub(r"\s*\(see\s+decl(?:ension)?\.?\)", "", value, flags=re.I).strip()
    value = re.sub(r"^or(?=[^\x00-\x7f])", "or ", value)
    return "—" if not value or not value.strip(" -—–") else value.rstrip("*† ")


def label(value):
    return LABELS.get(value.lower(), value[:1].upper() + value[1:])


def example(value):
    return re.search(r"[\u0370-\u03ff\u1f00-\u1fff\u0300-\u036f]+", value)


def matrix(title, columns, rows):
    return {"title": title, "columns": columns, "rows": rows}


def nominal(rows, groups=None):
    first = next(i for i, row in enumerate(rows) if row[0].lower() in NUMBERS)
    headers = rows[first - 1][2:] if first else []
    width = len(rows[first]) - 2
    models = rows[first][2:]
    blocks = {}
    current = None
    for number, case, *values in rows[first:]:
        if number:
            current = NUMBERS[number.lower()]
        if current != "Dual":
            blocks.setdefault(current, []).append([CASES[case.lower()], *map(form, values)])

    if headers and headers[0].lower() == "masc.":
        widths = [3] * (width // 3)
    elif headers and headers[0].lower() == "masc./fem.":
        widths = {2: [2], 4: [2, 2], 5: [2, 3]}[width]
    else:
        widths = [min(3, width - i) for i in range(0, width, 3)]

    tables = []
    start = 0
    for size in widths:
        end = start + size
        cols = [label(x) for x in headers[start:end]] if headers else models[start:end]
        group = groups[start // 3] if groups else rows[0][start + 2] if first == 2 else ""
        if not group and headers and len(widths) > 1:
            group = models[start]
        for number, body in blocks.items():
            selected = [[name, *values[start:end]] for name, *values in body]
            if any(value != "—" for _, *values in selected for value in values):
                title = f"{group.strip(chr(34))} · {number}" if group else number
                tables.append(matrix(title, cols, selected))
        start = end
    return tables


def finite(rows):
    headers = rows[0][2:]
    lanes = []
    for i, name in enumerate(headers):
        if name:
            lanes.append([label(name), [i]])
        else:
            lanes[-1][1].append(i)

    tables = []
    blocks = {}
    current = None
    nonfinite = []
    previous = None
    for number, person, *values in rows[1:]:
        if number:
            current = NUMBERS[number.lower()]
        if current == "Dual":
            continue
        if person and person not in PERSONS:
            previous = [label(person), *values]
            nonfinite.append(previous)
        elif person:
            previous = [PERSONS[person], *values]
            blocks.setdefault(current, []).append(previous)
        else:
            for i, value in enumerate(values, start=1):
                if value:
                    previous[i] = f"{previous[i]} {value}".strip()

    def columns(row, group):
        name, *values = row
        selected = (" ".join(values[i] for i in indexes if values[i]) for _, indexes in group)
        return [name, *map(form, selected)]

    wide = any(len(value) > 24 for body in blocks.values() for _, *row in body for value in row)
    step = 2 if wide else 3
    for i in range(0, len(lanes), step):
        group = lanes[i:i + step]
        names = [name for name, _ in group]
        for number, body in blocks.items():
            tables.append(matrix(number, names, [columns(row, group) for row in body]))
        if nonfinite:
            tables.append(matrix("Non-finite forms", names, [columns(row, group) for row in nonfinite]))
    return tables


def nonfinite(rows):
    pairs = []
    for row in rows:
        name, value = row[-2:]
        if name:
            pairs.append([label(name), form(value)])
        else:
            pairs[-1][1] += f"; {form(value)}"
    return [matrix("Non-finite forms", ["Form"], pairs)]


def numerals(rows):
    tables = []
    for group, indexes in (("Three", (3, 4)), ("Four", (5, 6))):
        tables.append(matrix(group + " · Plural", ["Masc. / Fem.", "Neuter"],
                             [[CASES[row[2]], *(form(row[i]) for i in indexes)] for row in rows[2:]]))
    return tables


def indirect_reflexive(rows):
    tables = []
    for title, index in (("Singular · All genders", 1), ("Plural · Masc. / Fem.", 3), ("Plural · Neuter", 5)):
        tables.append(matrix(title, ["Form"], [[CASES[row[0]], form(" ".join(row[index:index + 2]))]
                                               for row in rows[1:]]))
    return tables


def extract(directory):
    for collection, kind in KINDS.items():
        filename = directory / f"paradigms{collection}.html"
        tree = html.parse(str(filename), html.HTMLParser(encoding="utf-8"))
        for anchor in tree.xpath("//a[@name]"):
            source = anchor.get("name")
            number = re.fullmatch(r"(?:par|verbpdgm)(\d+)", source)
            if not number:
                continue
            heading = anchor.getnext()
            pattern = clean(heading.text_content()).replace(": ", " · ").replace("; ", ", ")
            tables = []
            element = heading.getnext()
            while element is not None and element.tag != "hr":
                if element.tag == "table":
                    rows = read_rows(element)
                    if source == "par25" and tables:
                        tables.extend(numerals(rows))
                    elif source == "par40":
                        tables.extend(indirect_reflexive(rows))
                    elif len(rows) > 1:
                        marker = next(row[0] for row in rows if row[0]) if any(row[0] for row in rows) else ""
                        if marker in ("sing.", "dual"):
                            groups = ("μι-verb active", "Aorist passive") if source == "verbpdgm60" else None
                            tables.extend(nominal(rows, groups))
                        elif marker == "s.":
                            tables.extend(finite(rows))
                        else:
                            tables.extend(nonfinite(rows))
                element = element.getnext()
            assert tables, source
            sample = next(example(value).group() for tbl in tables for _, *cells in tbl["rows"]
                          for value in cells if example(value))
            lead = example(pattern)
            if lead and lead.start() == 0 and kind == "Verb":
                sample = lead.group()
            yield {"slug": f"{kind.lower()}-{int(number[1]):02}", "lemma": sample, "kind": kind,
                   "pattern": pattern, "collection": collection, "anchor": source, "tables": tables}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Directory containing paradigms<Nouns, Adjectives, Pronouns, Verbs1–3>.html")
    args = parser.parse_args()
    entries = list(extract(args.source))
    assert len(entries) == 108 and len({entry["slug"] for entry in entries}) == 108
    print(json.dumps(entries, ensure_ascii=False, indent=2))
