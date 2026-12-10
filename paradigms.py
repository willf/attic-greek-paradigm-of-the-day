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
    return tuple(Paradigm(**(entry | {
        "tables": tuple(Table(table["title"], tuple(table["columns"]),
                              tuple(tuple(row) for row in table["rows"]))
                        for table in entry["tables"]),
    })) for entry in entries)


PARADIGMS = load_paradigms()
