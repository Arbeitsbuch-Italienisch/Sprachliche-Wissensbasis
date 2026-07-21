from __future__ import annotations

import argparse
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONTENT_ROOT = ROOT / "italienisch-arbeitsbuch-v0.1"
DEFAULT_OUTPUT = ROOT / "compiled" / "Arbeitsbuch.md"

TYPE_TITLES = {
    "grammar": "Grammatik",
    "verb": "Verben",
    "noun": "Nomen",
    "adjective": "Adjektive",
    "phrase": "Redewendungen und Formulierungen",
    "status": "Statusbegriffe",
    "theme": "Themen",
}

TYPE_ORDER = [
    "grammar",
    "verb",
    "noun",
    "adjective",
    "phrase",
    "status",
    "theme",
]

FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)(.*)\Z", re.DOTALL)
HEADING_RE = re.compile(r"^#\s+.+?\s*$", re.MULTILINE)


@dataclass(frozen=True)
class Entry:
    path: Path
    metadata: dict[str, Any]
    body: str

    @property
    def entry_id(self) -> str:
        return str(self.metadata["id"])

    @property
    def entry_type(self) -> str:
        return str(self.metadata["type"])

    @property
    def title(self) -> str:
        return str(self.metadata["italian"])


def parse_entry(path: Path) -> Entry | None:
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        return None

    metadata = yaml.safe_load(match.group(1))
    if not isinstance(metadata, dict):
        raise ValueError(f"{path}: YAML frontmatter must be a mapping")

    required = {"id", "type", "italian"}
    missing = sorted(required - metadata.keys())
    if missing:
        raise ValueError(f"{path}: missing fields: {', '.join(missing)}")

    body = match.group(2).strip()
    return Entry(path=path, metadata=metadata, body=body)


def load_entries() -> list[Entry]:
    entries: list[Entry] = []
    for path in sorted(CONTENT_ROOT.rglob("*.md")):
        entry = parse_entry(path)
        if entry is not None:
            entries.append(entry)

    ids = [entry.entry_id for entry in entries]
    duplicates = sorted(entry_id for entry_id, count in Counter(ids).items() if count > 1)
    if duplicates:
        raise ValueError(f"duplicate IDs: {', '.join(duplicates)}")

    return entries


def anchor(value: str) -> str:
    value = value.casefold().replace("_", "-")
    value = re.sub(r"[^\w\s-]", "", value, flags=re.UNICODE)
    value = re.sub(r"[\s-]+", "-", value).strip("-")
    return value


def without_leading_title(body: str) -> str:
    return HEADING_RE.sub("", body, count=1).strip()


def render_metadata(entry: Entry) -> list[str]:
    metadata = entry.metadata
    lines: list[str] = []

    german = metadata.get("german")
    if isinstance(german, list) and german:
        lines.append("**Deutsch:** " + ", ".join(str(item) for item in german))

    level = metadata.get("level")
    frequency = metadata.get("frequency")
    status = metadata.get("status")
    facts = []
    if level:
        facts.append(f"Niveau {level}")
    if isinstance(frequency, int):
        facts.append(f"Häufigkeit {frequency}")
    if status:
        facts.append(f"Status {status}")
    if facts:
        lines.append("**Einordnung:** " + " · ".join(facts))

    return lines


def render_entry(entry: Entry, known_entries: dict[str, Entry]) -> str:
    lines = [f"## {entry.title}", ""]
    lines.extend(render_metadata(entry))
    if len(lines) > 2:
        lines.append("")

    body = without_leading_title(entry.body)
    if body:
        lines.extend([body, ""])

    references: list[tuple[str, str]] = []
    for field in ("related", "see_also", "entries"):
        values = entry.metadata.get(field)
        if not isinstance(values, list):
            continue
        for reference in values:
            target = known_entries.get(str(reference))
            if target is not None:
                references.append((target.title, f"#{anchor(target.title)}"))
            else:
                references.append((str(reference), ""))

    if references:
        unique: list[tuple[str, str]] = []
        seen: set[str] = set()
        for label, href in references:
            key = href or label
            if key not in seen:
                seen.add(key)
                unique.append((label, href))
        links = [f"[{label}]({href})" if href else f"`{label}`" for label, href in unique]
        lines.extend(["**Siehe auch:** " + ", ".join(links), ""])

    lines.append("---")
    return "\n".join(lines)


def render_workbook(entries: list[Entry]) -> str:
    grouped: dict[str, list[Entry]] = defaultdict(list)
    for entry in entries:
        grouped[entry.entry_type].append(entry)

    for values in grouped.values():
        values.sort(key=lambda item: (item.title.casefold(), item.entry_id))

    known_entries = {entry.entry_id: entry for entry in entries}
    level_counts = Counter(str(entry.metadata.get("level", "ohne Niveau")) for entry in entries)

    lines = [
        "# Italienisch-Arbeitsbuch",
        "",
        "> Automatisch und deterministisch aus der sprachlichen Wissensbasis erzeugt.",
        "> Änderungen gehören in die Quelldateien, nicht in dieses Kompilat.",
        "",
        "## Bestand",
        "",
        f"- Einträge insgesamt: **{len(entries)}**",
    ]

    for level, count in sorted(level_counts.items()):
        lines.append(f"- {level}: **{count}**")

    lines.extend(["", "## Inhaltsverzeichnis", ""])
    ordered_types = TYPE_ORDER + sorted(set(grouped) - set(TYPE_ORDER))
    for entry_type in ordered_types:
        if not grouped.get(entry_type):
            continue
        title = TYPE_TITLES.get(entry_type, entry_type.title())
        lines.append(f"- [{title}](#{anchor(title)}) ({len(grouped[entry_type])})")

    lines.extend(["", "---", ""])

    for entry_type in ordered_types:
        values = grouped.get(entry_type)
        if not values:
            continue
        title = TYPE_TITLES.get(entry_type, entry_type.title())
        lines.extend([f"# {title}", ""])
        for entry in values:
            lines.extend([render_entry(entry, known_entries), ""])

    lines.extend(["# Alphabetisches Register", ""])
    for entry in sorted(entries, key=lambda item: (item.title.casefold(), item.entry_id)):
        lines.append(f"- [{entry.title}](#{anchor(entry.title)}) — `{entry.entry_id}`")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile the Italian workbook sources into one Markdown file.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    entries = load_entries()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_workbook(entries), encoding="utf-8", newline="\n")
    print(f"Compiled {len(entries)} entries to {output.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
