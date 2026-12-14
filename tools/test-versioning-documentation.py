"""Keep the current-version section from becoming a stale version pointer."""

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_current_version_section_points_to_source_without_a_version_literal():
    text = (ROOT / "docs/versioning.md").read_text(encoding="utf-8")
    sections = re.split(r"(?m)^## ", text)
    current = [section for section in sections if section.startswith("Current Version\n")]
    assert len(current) == 1
    assert "`VERSION`" in current[0]
    assert not re.search(r"\b\d+\.\d+\.\d+(?:[-+][\w.-]+)?\b", current[0])
