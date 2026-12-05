"""The scheduled stale action must not close work based on inactivity alone."""

from pathlib import Path
import re


def test_stale_action_never_closes_issues_or_pull_requests_for_age() -> None:
    workflow = Path(__file__).resolve().parents[1] / ".github/workflows/stale.yml"
    text = workflow.read_text(encoding="utf-8")
    inputs = re.findall(
        r"(?m)^\s+(days-before-(?:issue-|pr-)?close):\s*['\"]?(-?\d+)['\"]?\s*$",
        text,
    )
    values = dict(inputs)
    assert len(inputs) == len(values), "duplicate stale close input"
    assert values.get("days-before-close") == "-1", "automatic closure must be disabled"
    assert all(value == "-1" for value in values.values()), "specific inputs must not re-enable closure"
