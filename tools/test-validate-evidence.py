"""Exercise the release gate through its public command in a disposable repository."""

from pathlib import Path
import subprocess
import sys

import pytest

VALIDATOR = Path(__file__).with_name("validate-evidence.py").resolve()
LOG = "release/evidence/run.log"


@pytest.fixture
def repo(tmp_path):
    subprocess.run(["git", "init", "-q"], check=True, cwd=tmp_path)
    log = tmp_path / LOG
    log.parent.mkdir(parents=True)
    log.write_text("booted\n")
    (tmp_path / "README.md").write_text("unrelated")
    subprocess.run(["git", "add", "-f", LOG, "README.md"], check=True, cwd=tmp_path)
    return tmp_path


def row(name="boot", verified="true", path=LOG):
    return f"""
[[milestone.criteria_status]]
criterion = "{name}"
verified = {verified}
transcript = "{path}"
"""


def check(repo, rows, expected, *, version="0.6.0-beta.1", status="complete", goals='["boot"]'):
    (repo / "release/milestones.toml").write_text(f"""
[[milestone]]
version = "{version}"
status = "{status}"
exit_criteria = {goals}
{rows}
""")
    result = subprocess.run(
        [sys.executable, str(VALIDATOR)], cwd=repo, capture_output=True, text=True, timeout=15
    )
    assert not result.stderr, result.stderr
    assert result.returncode == expected, result.stdout


@pytest.mark.parametrize(
    "rows",
    [
        "",
        row(verified="false", path=""),
        row(verified='"false"'),
        row(path=""),
        row() + row(),
        row("other"),
        row() + row("extra"),
        row(path="release/evidence"),
        row(path="README.md"),
        row(path="release/evidence/../../README.md"),
        row(path="release/evidence/missing"),
    ],
)
def test_invalid_completion(repo, rows):
    check(repo, rows, 1)


@pytest.mark.parametrize("goals", ["[]", '["boot", "boot"]', '["boot", "login"]'])
def test_incomplete_coverage(repo, goals):
    check(repo, row(), 1, goals=goals)


def test_files(repo):
    log = repo / LOG
    log.write_bytes(b"")
    check(repo, row(), 1)
    log.unlink()
    log.symlink_to(repo / "README.md")
    check(repo, row(), 1)
    log.unlink()
    log.write_text("booted")
    check(repo, row(path=str(log)), 1)
    extra = log.with_name("untracked.log")
    extra.write_text("untracked")
    check(repo, row(path="release/evidence/untracked.log"), 1)


def test_valid_and_pending(repo):
    check(repo, row(), 0)
    check(repo, row(verified="false", path=""), 0, status="in-progress")
    check(repo, "", 0, status="planned")
    check(repo, row() + row("login"), 0, goals='["boot", "login"]')


@pytest.mark.parametrize("version", ["0.1.0-alpha.1", "0.2.0-alpha.1"])
def test_legacy_without_records_only(repo, version):
    check(repo, "", 0, version=version)
    check(repo, row(verified="false"), 1, version=version)
