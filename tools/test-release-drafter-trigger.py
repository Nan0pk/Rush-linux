"""Keep Release Drafter scoped to main pushes, never pull requests."""

from pathlib import Path


def test_release_drafter_trigger() -> None:
    text = (Path(__file__).resolve().parents[1] / ".github/workflows/release-drafter.yml").read_text(
        encoding="utf-8"
    )
    # Limit the assertion to the top-level trigger block; this narrow lexical
    # check complements the repository workflow validator, not a YAML parser.
    trigger = text.split("\non:\n", 1)[1].split("\njobs:\n", 1)[0]
    assert trigger == "  push:\n    branches:\n      - main\n"
