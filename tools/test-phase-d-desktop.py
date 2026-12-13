"""Exercise the capture wrapper's power checks without changing host services."""

import os
from pathlib import Path
import subprocess

import pytest

SOURCE = Path(__file__).with_name("phase-d-capture.sh").read_text()


def preflight(tmp_path, *args, overrides=None):
    # Run the actual parser and power checks with fixture paths, stopping before
    # any output directory or service operations. No root or real runuser.
    parser = SOURCE[SOURCE.index('ARM=""') : SOURCE.index('[[ -n "$ARM"')]
    checks = SOURCE[SOURCE.index("desktop_preflight()") : SOURCE.index("# Seed the arm")]
    script = (
        "set -euo pipefail\n"
        + parser
        + """
USER_UID=1000
DESKTOP_USER=tester
runuser() {
    [[ "$1 $2 $3 $4" == "-u tester -- cat" ]] || return 2
    cat "$5"
}
"""
        + checks.replace("/sys/class/", "./")
        + 'echo "$PROFILE $ENERGY_SOURCE $AC_OK $battery_pct"\n'
    )
    return subprocess.run(
        ["bash", "-c", script, "test", *args],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        env={"PATH": os.environ["PATH"], **(overrides or {})},
        timeout=5,
    )


@pytest.fixture
def host(tmp_path):
    (tmp_path / "power_supply").mkdir()
    domain = tmp_path / "powercap/intel-rapl:0"
    domain.mkdir(parents=True)
    (domain / "name").write_text("package-0\n")
    (domain / "energy_uj").write_text("12345\n")
    return tmp_path


def test_desktop_is_explicit_and_counter_is_pinned(host):
    result = preflight(host, "--desktop")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "desktop rapl 1 na"
    assert preflight(host).returncode != 0
    assert preflight(host, "--ac-ok").returncode != 0
    assert 'RUSHBENCH_ENERGY_SOURCE="$ENERGY_SOURCE"' in SOURCE
    assert 'RUSHBENCH_CAPTURE_PROFILE="$PROFILE"' in SOURCE


def test_laptop_keeps_battery_checks(host):
    battery = host / "power_supply/BAT1"
    battery.mkdir()
    (battery / "type").write_text("Battery")
    (battery / "capacity").write_text("80")
    assert preflight(host).stdout.strip() == "laptop battery 0 80"
    assert preflight(host, "--desktop").returncode != 0
    (battery / "capacity").write_text("20")
    assert preflight(host).returncode != 0


@pytest.mark.parametrize(
    "field,value", [("name", "dram"), ("energy_uj", "invalid"), ("energy_uj", None)]
)
def test_desktop_rejects_unusable_counter(host, field, value):
    path = host / "powercap/intel-rapl:0" / field
    if value is None:
        path.unlink()
    else:
        path.write_text(value)
    assert preflight(host, "--desktop").returncode != 0


def test_desktop_refuses_inherited_test_settings(host):
    result = preflight(host, "--desktop", overrides={"RUSHBENCH_MOCK_ON_AC": "true"})
    assert result.returncode != 0
    assert "RUSHBENCH_MOCK_ON_AC" in result.stderr
