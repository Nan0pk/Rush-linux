"""Linux inventory must also work in environments without CPU sysfs."""

from pathlib import Path
import runpy
from unittest.mock import patch

import pytest

collect_cpu = runpy.run_path(str(Path(__file__).with_name("collect-hardware-inventory.py")))[
    "collect_cpu"
]


@pytest.mark.parametrize("error", [FileNotFoundError, PermissionError, None])
def test_unavailable_topology(monkeypatch, error):
    monkeypatch.setitem(collect_cpu.__globals__, "safe_read", lambda path: "")
    with patch("os.listdir", side_effect=error, return_value=["cpufreq"]):
        cpu = collect_cpu()
    for field in ("online_cpus", "physical_cores", "sockets", "threads_per_core"):
        assert cpu[field] == "unknown"


def test_available_topology(monkeypatch):
    def read(path):
        if path.endswith("/cpu1/online"):
            return "0"
        if path.endswith(("/physical_package_id", "/core_id")):
            return "0"
        return ""

    monkeypatch.setitem(collect_cpu.__globals__, "safe_read", read)
    with patch("os.listdir", return_value=["cpu0", "cpu1", "cpufreq"]):
        cpu = collect_cpu()
    assert cpu["online_cpus"] == cpu["physical_cores"] == cpu["sockets"] == 1
    assert cpu["threads_per_core"] == 1.0
