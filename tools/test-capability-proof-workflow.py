"""Guard the kernel proof's negative journal assertion against errexit mistakes."""

import os
from pathlib import Path
import subprocess
import textwrap

import pytest


@pytest.mark.parametrize(
    "journal,expected", [("normal shutdown\n", 0), ("Scheduled restart job\n", 1), (None, 1)]
)
def test_forbidden_restart_prevents_success_marker(
    tmp_path: Path, journal: str | None, expected: int
) -> None:
    workflow = Path(__file__).resolve().parents[1] / ".github/workflows/capability-sealing-kernel-proof.yml"
    text = workflow.read_text(encoding="utf-8")
    start = "          if grep -qF 'Scheduled restart job' /tmp/d0-non75.log; then\n"
    end = "          fi\n"
    assert text.count(start) == 1
    block = start + text.split(start, 1)[1].split(end, 1)[0] + end
    script = textwrap.dedent(block).replace("/tmp/d0-non75.log", '"$JOURNAL"')
    log = tmp_path / "journal.log"
    if journal is not None:
        log.write_text(journal, encoding="utf-8")
    result = subprocess.run(
        ["bash", "-e", "-c", script + "\necho proof-pass-marker\n"],
        env={**os.environ, "JOURNAL": str(log)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == expected
    assert ("proof-pass-marker" in result.stdout) == (expected == 0)
