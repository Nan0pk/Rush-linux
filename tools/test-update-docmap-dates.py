"""The docmap date recorder must not assert verification by inference."""

from datetime import date
import importlib.util
from pathlib import Path
import subprocess
import sys
import tomllib

import pytest

SCRIPT = Path(__file__).with_name("update-docmap-dates.py")
spec = importlib.util.spec_from_file_location("update_docmap_dates", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

MAP = '''[docs."first.md"]
last_verified = "2026-07-22"
[docs."second.md"]
deps = ["first.md"]
last_verified = "2026-07-22"
'''


def test_only_explicit_section_changes_when_dates_are_shared() -> None:
    result = module.update_verified_dates(MAP, ["second.md"], date(2026, 12, 5))
    parsed = tomllib.loads(result)["docs"]
    assert parsed["first.md"]["last_verified"] == "2026-07-22"
    assert parsed["second.md"]["last_verified"] == "2026-12-05"


def test_dependencies_are_not_implicitly_verified() -> None:
    result = module.update_verified_dates(MAP, ["first.md"], date(2026, 12, 5))
    assert tomllib.loads(result)["docs"]["second.md"]["last_verified"] == "2026-07-22"


@pytest.mark.parametrize("paths", [[], ["unknown.md"], ["first.md", "first.md"]])
def test_invalid_requests_raise(paths: list[str]) -> None:
    with pytest.raises(ValueError):
        module.update_verified_dates(MAP, paths, date(2026, 12, 5))


def test_invalid_section_date_is_rejected() -> None:
    with pytest.raises(ValueError):
        module.update_verified_dates(MAP.replace("2026-07-22", "not-a-date", 1), ["first.md"], date(2026, 12, 5))


def test_verification_date_must_not_move_backwards() -> None:
    with pytest.raises(ValueError, match="backwards"):
        module.update_verified_dates(MAP, ["first.md"], date(2026, 1, 1))


def test_cli_rejects_mixed_valid_and_missing_paths_without_writing(tmp_path: Path) -> None:
    tools = tmp_path / "tools"
    tools.mkdir()
    script = tools / SCRIPT.name
    script.write_bytes(SCRIPT.read_bytes())
    docs = tmp_path / "docs"
    docs.mkdir()
    docmap = docs / "docmap.toml"
    docmap.write_text(MAP, encoding="utf-8")
    (tmp_path / "first.md").write_text("first", encoding="utf-8")
    before = docmap.read_bytes()
    result = subprocess.run(
        [sys.executable, str(script), "--verified", "first.md", "--verified", "missing.md"],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0
    assert docmap.read_bytes() == before


def test_no_arguments_cannot_modify_real_docmap() -> None:
    docmap = SCRIPT.parent.parent / "docs" / "docmap.toml"
    before = docmap.read_bytes()
    result = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, check=False)
    assert result.returncode != 0
    assert docmap.read_bytes() == before
