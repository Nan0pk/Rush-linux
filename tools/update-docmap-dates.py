#!/usr/bin/env python3
"""Record explicit human/agent verification in the active documentation map.

This tool cannot verify documentation. Callers must inspect each named document
against the code, dependencies, and current repository truth before recording it.
Changes to a document or its dependencies alone are not verification.
"""

import argparse
from datetime import date
import json
from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).resolve().parent.parent
DOCMAP_PATH = ROOT / "docs" / "docmap.toml"


def update_verified_dates(text: str, paths: list[str], verified_on: date) -> str:
    """Return updated text, or raise without changing the input on any error."""
    entries = tomllib.loads(text).get("docs", {})
    if not paths:
        raise ValueError("name at least one explicitly verified document")
    if len(set(paths)) != len(paths):
        raise ValueError("duplicate document path")

    updated = text
    for path in paths:
        entry = entries.get(path)
        if not isinstance(entry, dict):
            raise ValueError(f"unknown document: {path}")
        old_date = entry.get("last_verified")
        if not isinstance(old_date, str):
            raise ValueError(f"missing or non-string last_verified: {path}")
        try:
            previous_date = date.fromisoformat(old_date)
        except ValueError as exc:
            raise ValueError(f"invalid last_verified date: {path}") from exc
        if previous_date > verified_on:
            raise ValueError(f"refusing to move last_verified backwards: {path}")
        header = f"[docs.{json.dumps(path, ensure_ascii=False)}]"
        matches = list(re.finditer(rf"(?m)^{re.escape(header)}[ \t]*(?:#.*)?$", updated))
        if len(matches) != 1:
            raise ValueError(f"document section is missing or ambiguous: {path}")
        start = matches[0].end()
        next_section = re.search(r"(?m)^\[", updated[start:])
        end = start + next_section.start() if next_section else len(updated)
        section = updated[start:end]
        pattern = re.compile(r'(?m)^(last_verified[ \t]*=[ \t]*)"([0-9]{4}-[0-9]{2}-[0-9]{2})"([ \t]*(?:#.*)?)$')
        date_matches = list(pattern.finditer(section))
        if len(date_matches) != 1 or date_matches[0].group(2) != old_date:
            raise ValueError(f"last_verified line is missing or ambiguous: {path}")
        section = pattern.sub(lambda match: match.group(1) + f'"{verified_on.isoformat()}"' + match.group(3), section, count=1)
        updated = updated[:start] + section + updated[end:]
    tomllib.loads(updated)
    return updated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verified", action="append", required=True, metavar="PATH",
        help="a docmap path that you have actually checked against repository truth (repeatable)",
    )
    args = parser.parse_args()
    try:
        for path in args.verified:
            resolved = (ROOT / path).resolve()
            if not resolved.is_relative_to(ROOT.resolve()) or not resolved.is_file():
                raise ValueError(f"document is absent or outside the repository: {path}")
        original = DOCMAP_PATH.read_text(encoding="utf-8")
        updated = update_verified_dates(original, args.verified, date.today())
    except (ValueError, OSError, tomllib.TOMLDecodeError) as exc:
        parser.error(str(exc))
    if updated != original:
        DOCMAP_PATH.write_text(updated, encoding="utf-8")
    print(f"Recorded explicit verification for {len(args.verified)} document(s).")


if __name__ == "__main__":
    main()
