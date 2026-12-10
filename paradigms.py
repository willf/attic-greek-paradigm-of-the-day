"""Typed access to the complete Attic Greek paradigm dataset."""

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path


EPOCH = date(2026, 12, 10)
TIME_ZONE = "America/Detroit"
SITE_NAME = "Attic Greek Paradigm of the Day"


@dataclass(frozen=True)
class Table:
    title: str
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Paradigm:
    slug: str
    lemma: str
    kind: str
    pattern: str
    collection: str
    anchor: str
    tables: tuple[Table, ...]

    @property
    def reference(self):
        return f"http://atticgreek.org/paradigms/paradigms{self.collection}.html#{self.anchor}"


def load_paradigms():
    path = Path(__file__).with_name("paradigms.json")
    entries = json.loads(path.read_text(encoding="utf-8"))
    entries_by_slug = {entry["slug"]: entry for entry in entries}
    order = path.with_name("rotation.txt").read_text(encoding="utf-8").splitlines()
    if len(order) != len(entries) or len(entries_by_slug) != len(entries) or set(order) != set(entries_by_slug):
        raise ValueError("rotation.txt must list each paradigm slug exactly once.")

    paradigms = []
    for slug in order:
        entry = entries_by_slug[slug]
        tables = tuple(Table(table["title"], tuple(table["columns"]),
                             tuple(tuple(row) for row in table["rows"]))
                       for table in entry["tables"])
        paradigms.append(Paradigm(**(entry | {"tables": tables})))
    return tuple(paradigms)


PARADIGMS = load_paradigms()
