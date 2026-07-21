#!/usr/bin/env python3
"""Validate Markdown content files and their YAML frontmatter."""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
EXEMPT_FILES = {
    Path("italienisch-arbeitsbuch-v0.1/00 Grundgesetz.md"),
    Path("italienisch-arbeitsbuch-v0.1/README.md"),
    Path("italienisch-arbeitsbuch-v0.1/meta/Dateispezifikation.md"),
    Path("italienisch-arbeitsbuch-v0.1/meta/Inhaltsverzeichnis.md"),
    Path("italienisch-arbeitsbuch-v0.1/meta/Manifest.md"),
}
REQUIRED_FIELDS = {
    "id",
    "type",
    "italian",
    "german",
    "frequency",
    "level",
    "status",
    "tags",
}
ALLOWED_TYPES = {
    "noun",
    "verb",
    "adjective",
    "phrase",
    "grammar",
    "theme",
    "status",
}
ID_PATTERN = re.compile(r"^[^\W\d_][\w-]*\.[^\W_][\w-]*$", re.UNICODE)

def read_frontmatter(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    if not lines or lines[0].strip() != "---":
        return None, "YAML-Frontmatter beginnt nicht in Zeile 1 mit '---'"

    try:
        closing_index = next(
            index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"
        )
    except StopIteration:
        return None, "abschließendes '---' des YAML-Frontmatters fehlt"

    raw_frontmatter = "\n".join(lines[1:closing_index])
    try:
        data = yaml.safe_load(raw_frontmatter)
    except yaml.YAMLError as exc:
        return None, f"ungültiges YAML: {exc}"

    if not isinstance(data, dict):
        return None, "YAML-Frontmatter muss ein Objekt sein"

    return data, None


def validate_file(path: Path) -> tuple[list[str], str | None]:
    errors: list[str] = []
    relative_path = path.relative_to(ROOT)
    data, parse_error = read_frontmatter(path)

    if parse_error:
        return [parse_error], None
    assert data is not None

    missing = sorted(REQUIRED_FIELDS - data.keys())
    if missing:
        errors.append(f"Pflichtfelder fehlen: {', '.join(missing)}")

    entry_id = data.get("id")
    entry_type = data.get("type")

    if entry_type is not None and entry_type not in ALLOWED_TYPES:
        errors.append(f"unbekannter type: {entry_type!r}")

    if entry_id is not None:
        if not isinstance(entry_id, str) or not ID_PATTERN.fullmatch(entry_id):
            errors.append(f"id entspricht nicht '<type>.<slug>': {entry_id!r}")
        elif entry_type is not None and not entry_id.startswith(f"{entry_type}."):
            errors.append(f"id-Präfix passt nicht zu type: {entry_id!r} / {entry_type!r}")

    german = data.get("german")
    if german is not None and (
        not isinstance(german, list)
        or not german
        or any(not isinstance(value, str) or not value.strip() for value in german)
    ):
        errors.append("german muss eine nichtleere Liste von Texten sein")

    tags = data.get("tags")
    if tags is not None and (
        not isinstance(tags, list)
        or any(not isinstance(value, str) or not value.strip() for value in tags)
    ):
        errors.append("tags muss eine Liste von Texten sein")

    frequency = data.get("frequency")
    if frequency is not None and (
        isinstance(frequency, bool) or not isinstance(frequency, int)
    ):
        errors.append("frequency muss eine ganze Zahl sein")

    for field in ("italian", "level", "status"):
        value = data.get(field)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            errors.append(f"{field} muss ein nichtleerer Text sein")

    return errors, entry_id if isinstance(entry_id, str) else None


def main() -> int:
    errors_by_file: dict[Path, list[str]] = defaultdict(list)
    ids: dict[str, list[Path]] = defaultdict(list)
    checked = 0

    for path in sorted(ROOT.rglob("*.md")):
        relative_path = path.relative_to(ROOT)
        if relative_path in EXEMPT_FILES:
            continue

        checked += 1
        errors, entry_id = validate_file(path)
        errors_by_file[relative_path].extend(errors)
        if entry_id:
            ids[entry_id].append(relative_path)

    for entry_id, paths in ids.items():
        if len(paths) > 1:
            locations = ", ".join(str(path) for path in paths)
            for path in paths:
                errors_by_file[path].append(
                    f"id ist nicht eindeutig: {entry_id!r} kommt vor in {locations}"
                )

    errors_by_file = {path: errors for path, errors in errors_by_file.items() if errors}
    if errors_by_file:
        print(f"Validierung fehlgeschlagen: {len(errors_by_file)} Datei(en) mit Fehlern.\n")
        for path, errors in sorted(errors_by_file.items()):
            print(path)
            for error in errors:
                print(f"  - {error}")
        return 1

    print(f"Validierung erfolgreich: {checked} Inhaltsdateien geprüft.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
