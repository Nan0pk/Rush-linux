#!/usr/bin/env python3
"""Focused regression tests for the Windows one-command LiveDev path."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import hashlib
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_front_page_download_fails_closed_before_execution():
    readme = (ROOT / "README.md").read_text()
    assert "curl.exe -fL -o livedev-bootstrap.ps1" in readme
    assert "as Administrator" in readme
    command = next(line for line in readme.splitlines() if "curl.exe -fL" in line)
    assert "$LASTEXITCODE -ne 0" in command
    assert command.index("$LASTEXITCODE -ne 0") < command.index("powershell -ExecutionPolicy")


def test_windows_bootstrap_uses_shared_strict_pipeline():
    source = (TOOLS / "livedev-bootstrap.ps1").read_text()
    for required in (
        "ensure-fresh",
        "collect-hardware-inventory.py",
        "testos_prepare_usb.py",
        "rush-safe-copy-tree.py",
        "validate-testos-evidence.py",
        "rush-submit-evidence",
        "TESTOS_IMAGE_COMMIT",
    ):
        assert required in source
    assert "Submit-TestosResults" not in source
    assert "x-access-token:" not in source
    assert "rush-livedev-resume-" not in source
    assert "Get-CheckpointDataIfPresent" in source
    assert "Reusing checkpoint inventory" in source
    assert "Reusing checkpoint plan" in source
    assert "preserving it without another disk write" in source
    assert "refusing to downgrade or replace the run" in source


def test_checkpoint_save_uses_cross_platform_atomic_replace(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    module = _load("checkpoint_windows_replace_test", TOOLS / "rush-livedev-checkpoint.py")
    checkpoint = tmp_path / "livedev-checkpoint.json"
    monkeypatch.setattr(module, "checkpoint_path", lambda: checkpoint)
    real_replace = os.replace
    replacements: list[tuple[Path, Path]] = []

    def replace(source, destination):
        replacements.append((Path(source), Path(destination)))
        real_replace(source, destination)

    monkeypatch.setattr(module.os, "replace", replace)
    module.save_checkpoint({"run_id": "windows-run-1", "phase": "preflight"})
    module.save_checkpoint({"run_id": "windows-run-1", "phase": "plan_ready"})

    assert json.loads(checkpoint.read_text())["phase"] == "plan_ready"
    assert len(replacements) == 2
    assert all(destination == checkpoint for _, destination in replacements)


def test_mock_scenarios_use_cross_platform_commands_and_show_stderr():
    scenarios = (TOOLS / "livedev-e2e-dry-run.py").read_text()
    entrypoint = (TOOLS / "livedev-next").read_text()
    pr_lib = (TOOLS / "rush_pr_lib.py").read_text()
    assert '["python3", str(_TOOLS_DIR / "validate-hwtest-evidence.py")' not in scenarios
    assert '["python3", str(validator_path), "--bundle", str(run_dir)]' not in pr_lib
    assert '"argv": ["false"]' not in scenarios
    assert '[sys.executable, "-c", "raise SystemExit(1)"]' in scenarios
    assert "_print_result(label, rc, stdout, stderr)" in entrypoint


def test_mock_status_output_is_cp1252_safe():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import importlib.util, pathlib, sys; "
                "sys.stdout.reconfigure(encoding='cp1252', errors='strict'); "
                "p=pathlib.Path('tools/livedev-e2e-dry-run.py'); "
                "s=importlib.util.spec_from_file_location('livedev_cp1252', p); "
                "m=importlib.util.module_from_spec(s); sys.modules[s.name]=m; "
                "s.loader.exec_module(m); m._step('native Windows output')"
            ),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "[OK] native Windows output" in result.stdout


def test_repository_checks_select_a_working_python_on_windows():
    checks = (TOOLS / "checks.sh").read_text()
    assert "for candidate in python3 python" in checks
    assert 'PYTHON=("$candidate")' in checks
    assert "export PYTHONUTF8=1" in checks
    assert '"${PYTHON[@]}" tools/check-workflow-safety.py' in checks


@pytest.mark.skipif(os.name != "nt", reason="native Windows PowerShell resume test")
def test_native_plan_ready_resume_preserves_contract(tmp_path: Path):
    local_app_data = tmp_path / "LocalAppData"
    run_id = "run-windows-resume-0001"
    run_dir = local_app_data / "Rush" / "livedev-runs" / run_id
    run_dir.mkdir(parents=True)
    inventory = run_dir / "hardware-inventory.json"
    plan = run_dir / "plan.json"
    inventory.write_text('{"schema":"rush-hardware-inventory-v1"}\n')
    plan.write_text('{"plan_kind":"rush-autopilot-plan","schema_version":1}\n')
    checkpoint = local_app_data / "Rush" / "livedev-checkpoint.json"
    checkpoint.write_text(json.dumps({
        "run_id": run_id,
        "phase": "plan_ready",
        "run_dir": str(run_dir),
        "plan_path": str(plan),
        "inventory_path": str(inventory),
        "branch": "",
        "pr_url": "",
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }, indent=2))
    before = {
        path: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (inventory, plan)
    }
    env = os.environ.copy()
    env["LOCALAPPDATA"] = str(local_app_data)
    env["RUSH_LIVEDEV_REPO_DIR"] = str(ROOT)
    env["RUSH_LIVEDEV_TEST_STOP_BEFORE_USB"] = "1"
    result = subprocess.run(
        [
            "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", str(TOOLS / "livedev-bootstrap.ps1"), "-Auto",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert f"Reusing checkpoint inventory: {inventory}" in result.stdout
    assert f"Reusing checkpoint plan: {plan}" in result.stdout
    assert "Mock verification passed." in result.stdout
    assert "stopping before USB access" in result.stdout
    assert "collect-hardware-inventory.py" not in result.stdout
    assert "Plan generation failed" not in result.stdout
    assert json.loads(checkpoint.read_text())["phase"] == "plan_ready"
    assert json.loads(checkpoint.read_text())["run_id"] == run_id
    for path, digest in before.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest


def test_release_publishes_checksummed_image_commit_metadata():
    workflow = (ROOT / ".github/workflows/release-testos.yml").read_text()
    assert 'git rev-parse HEAD > "$STAGE/testos-image-commit.txt"' in workflow
    assert 'cp VERSION "$STAGE/testos-version.txt"' in workflow
    # The metadata is created before the existing wildcard SHA256SUMS command.
    assert workflow.index("testos-image-commit.txt") < workflow.index("sha256sum * > SHA256SUMS")
    assert workflow.index("testos-version.txt") < workflow.index("sha256sum * > SHA256SUMS")


def test_release_smoke_boot_injects_verified_run_intent_first():
    workflow = (ROOT / ".github/workflows/release-testos.yml").read_text()
    inject = workflow.index("Inject verified smoke-test run intent")
    prepare = workflow.index("tools/testos_prepare_usb.py", inject)
    boot = workflow.index("Boot in QEMU and wait for testOS menu", prepare)
    assert inject < prepare < boot
    assert "--testos-image-commit" in workflow[prepare:boot]
    assert "--testos-version" in workflow[prepare:boot]
    assert "--baseline-only" in workflow[inject:boot]


def test_installers_fail_closed_and_emit_identity_markers():
    for path in (ROOT / "testos/install.sh", ROOT / "testos/install.ps1"):
        source = path.read_text()
        assert "testos-image-commit.txt" in source
        assert "testos-version.txt" in source
        assert "TESTOS_RAW_IMAGE:" in source
        assert "TESTOS_USB_DEVICE:" in source
        assert "TESTOS_IMAGE_COMMIT:" in source
        assert "TESTOS_VERSION:" in source
        assert "Refusing" in source or "refusing" in source
        assert "TESTOS_VERSION:" in source

    shell_installer = (ROOT / "testos/install.sh").read_text()
    windows_installer = (ROOT / "testos/install.ps1").read_text()
    assert 'TESTOS_VERSION: ${TESTOS_VERSION}' in shell_installer
    assert 'TESTOS_VERSION: $TestosVersion' in windows_installer
    assert 'TESTOS_VERSION: ${VERSION#v}' not in shell_installer
    assert "TESTOS_VERSION: $($Version.TrimStart('v'))" not in windows_installer

    assert "Administrator privileges are required. Refusing disk access" in windows_installer
    assert "Continuing anyway" not in windows_installer


def test_prepare_usb_requires_image_commit(tmp_path: Path):
    module = _load("testos_prepare_usb_windows_test", TOOLS / "testos_prepare_usb.py")
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"source_commit": "0" * 40}))
    image = tmp_path / "testos.raw"
    image.write_bytes(b"image")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    raw, _ = module.generate_run_intent(
        repo_root=ROOT,
        plan_path=plan,
        image_path=image,
        run_id="windows-test-0001",
        checkpoint_nonce="ckpt-windows-test-0001",
        testos_image_commit=head,
        testos_version=(ROOT / "VERSION").read_text().strip(),
    )
    assert json.loads(raw)["testos_image_commit"] == head
    with pytest.raises(RuntimeError, match="40 lowercase hex"):
        module.generate_run_intent(
            repo_root=ROOT,
            plan_path=plan,
            image_path=image,
            run_id="windows-test-0001",
            checkpoint_nonce="ckpt-windows-test-0001",
            testos_image_commit="bad",
            testos_version=(ROOT / "VERSION").read_text().strip(),
        )


def test_reparse_attribute_hook(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    sys.path.insert(0, str(TOOLS))
    import rush_path_safety as safety

    monkeypatch.setattr(safety.sys, "platform", "win32")
    monkeypatch.setattr(safety, "_get_windows_file_attributes", lambda _p: 0x0400)
    assert safety._is_windows_reparse_point(tmp_path)
    monkeypatch.setattr(safety, "_get_windows_file_attributes", lambda _p: 0)
    assert not safety._is_windows_reparse_point(tmp_path)


def test_windows_inventory_mapping_contains_no_identifiers():
    module = _load("inventory_windows_test", TOOLS / "collect-hardware-inventory.py")
    inventory = module._windows_inventory_from_payload({
        "computer_system": {"Manufacturer": "HP", "Model": "HP Laptop", "TotalPhysicalMemory": 8 * 1024**3},
        "processor": {"Name": "Intel CPU", "NumberOfCores": 4, "NumberOfLogicalProcessors": 8},
        "video_controllers": [{"Name": "Intel GPU", "AdapterRAM": 1024}],
        "disk_drives": [{"MediaType": "Fixed", "InterfaceType": "SCSI", "Size": 512000000000}],
        "operating_system": {"Caption": "Windows 11", "Version": "10.0", "OSArchitecture": "64-bit"},
        "battery": {"BatteryStatus": 2, "EstimatedChargeRemaining": 100},
        "battery_design_capacity": 41051,
        "battery_full_capacity": 36413,
    })
    encoded = json.dumps(inventory).lower()
    for forbidden in ("serialnumber", "uuid", "macaddress", "hostname", "username", "productkey"):
        assert forbidden not in encoded
    assert inventory["battery"]["health_pct"] == 88.7


@pytest.mark.skipif(os.name != "nt", reason="native Windows junction test")
def test_native_windows_junction_is_rejected(tmp_path: Path):
    sys.path.insert(0, str(TOOLS))
    import rush_path_safety as safety

    target = tmp_path / "target"
    junction = tmp_path / "junction"
    target.mkdir()
    result = subprocess.run(
        ["cmd.exe", "/d", "/c", "mklink", "/J", str(junction), str(target)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    try:
        assert safety._is_windows_reparse_point(junction)
        assert junction in safety.reject_non_regular(tmp_path)
    finally:
        os.rmdir(junction)


def _run_kit(tmp_path, script):
    shell = shutil.which("powershell.exe" if os.name == "nt" else "pwsh")
    if not shell:
        if os.name == "nt":
            pytest.fail("Windows PowerShell missing")
        pytest.skip("PowerShell unavailable")
    fixture = tmp_path / "kit-test.ps1"
    fixture.write_text(
        "$ErrorActionPreference = 'Stop'\n. ./tools/livedev-windows.ps1\n" + script,
        encoding="ascii",
    )
    result = subprocess.run(
        [shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(fixture)],
        cwd=ROOT, env={**os.environ, "LOCALAPPDATA": str(tmp_path)},
        capture_output=True, text=True, timeout=45,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_quick_windows_offline_allowlist(tmp_path):
    _run_kit(tmp_path, """
function Get-CimInstance($class) {
    if ($class -eq 'Win32_Battery') { return }
    [pscustomobject]@{Name='model'; TotalPhysicalMemory=8GB; BuildNumber=22631
        Architecture=9; NumberOfLogicalProcessors=4; SerialNumber='PRIVATE'; UserName='PRIVATE'}
}
function Invoke-RestMethod { throw 'network' }
function Get-Disk { throw 'disk access' }
function Read-Host { return '' }
Start-WindowsTest Menu
Start-WindowsTest Quick
""")
    files = list((tmp_path / "Rush" / "Reports").glob("*.json"))
    assert len(files) == 2
    assert json.loads(files[0].read_bytes()) == {
        "kind": "rush-windows-inventory-v1", "linux_evidence": False,
        "windows_build": 22631, "cpu": "model", "architecture_code": 9,
        "logical_processors": 4, "ram_gib": 8, "graphics": ["model"], "battery_present": False,
    }


def test_kit_blocks_incomplete_release_and_unsafe_hosts(tmp_path):
    _run_kit(tmp_path, """
$assets = @('testos-x.raw','SHA256SUMS')
function Invoke-RestMethod {
    [pscustomobject]@{ draft=$true }
    [pscustomobject]@{ draft=$false; tag_name='vX'; assets=@($assets | ForEach-Object { @{name=$_} }) }
}
$missing = @(Get-ReleaseBlockers)
if ($missing.Count -ne 2 -or !$missing[0].EndsWith('commit.txt') -or !$missing[1].EndsWith('version.txt')) { throw "$missing" }
$assets += @('testos-image-commit.txt','testos-version.txt')
if (@(Get-ReleaseBlockers).Count) { throw 'complete release' }
function Get-CimInstance { @{Architecture=9} }
function Confirm-SecureBootUEFI { $secure }
function Get-BitLockerVolume { $volume }
$secure = $true
$volume = @{VolumeStatus='FullyEncrypted';ProtectionStatus='Off'}
if (@(Get-HostBlockers).Count -lt 2) { throw 'protected' }
$secure = $null
$volume = $null
if (@(Get-HostBlockers).Count -lt 2) { throw 'unknown' }
$secure = $false
$volume = @{VolumeStatus='FullyDecrypted';ProtectionStatus='Off'}
if ([Environment]::Is64BitProcess -and @(Get-HostBlockers).Count) { throw 'compatible' }
$drive = @{Number=2;BusType='USB';IsSystem=$false;IsBoot=$false;IsOffline=$false;IsReadOnly=$false;UniqueId='a'}
function Get-Disk { $drives }
$drives = @($drive)
if ((Get-TestDisk).Number -ne 2) { throw 'candidate' }
foreach ($case in 'multiple','system','unknown') {
    $drives = @($drive)
    if ($case -eq 'multiple') { $drives += $drive }
    if ($case -eq 'system') { $drive.IsSystem=$true }
    if ($case -eq 'unknown') { $drive.Remove('IsSystem') }
    try { Get-TestDisk } catch { continue }
    throw "accepted $case"
}
""")


def test_windows_rechecks_target_and_exports_only_after_validation():
    installer = (ROOT / "testos/install.ps1").read_text()
    start = installer.index("Confirmation was not 'yes'")
    assert installer.index("Type 'yes' to erase") < installer.index("$Confirm = Read-Host") < start
    assert "diskpart" not in installer.lower()
    assert "skipping download and decompression" not in installer
    clear = installer.index("Clear-Disk -Number")
    assert start < installer.index("Assert-TargetDisk", start) < clear
    assert clear < installer.index("Assert-TargetDisk", clear) < installer.index("[System.IO.FileStream]::new(", clear)
    bootstrap = (TOOLS / "livedev-bootstrap.ps1").read_text()
    resume = bootstrap.split("function Do-Resume")[1]
    assert resume.index("--strict") < resume.index('Save-Checkpoint $runId "validated"') < resume.index("if ($LocalZip)")
    assert "return" in resume.split("CreateFromDirectory")[1].split("rush-submit-evidence")[0]


def test_local_zip_never_submits_or_exports_failed_validation(tmp_path):
    import zipfile

    _run_kit(tmp_path, r"""
$src = Get-Content -Raw ./tools/livedev-bootstrap.ps1
$body = $src.Substring($src.IndexOf('function Get-RushSha256'))
. ([scriptblock]::Create($body.Substring(0, $body.IndexOf('# --- USB result detection'))))
function Ensure-Repo {}
function Write-Info {}
function Write-OK {}
function Write-Err($message) { throw $message }
function Save-Checkpoint {}
function Test-ReparsePoint { return $false }
function Get-CheckpointData { @{run_id='run-demo';run_dir=$env:LOCALAPPDATA;plan_path=$plan} }
function Copy-MatchingResultsIntoRunDir($dest) { Copy-Item $plan $dest; return $true }
function Invoke-Python {
    if ($args[0] -notlike '*validate-testos-evidence.py' -or $args -notcontains '--strict') { throw 'unexpected command' }
    $global:LASTEXITCODE = $status
}
$plan = Join-Path $env:LOCALAPPDATA 'plan.json'
Set-Content -Path $plan -Value '{}'
if ((Get-RushSha256 $plan) -notmatch '^[0-9a-f]{64}$') { throw 'invalid digest' }
$LocalZip = $true
$status = 1
try { Do-Resume; throw 'accepted invalid evidence' } catch {
    if ($_.Exception.Message -notlike 'Strict evidence validation failed*') { throw }
}
if (Get-ChildItem $env:LOCALAPPDATA -Filter '*.zip*') { throw 'premature export' }
$status = 0
Do-Resume
""")
    archive, = tmp_path.glob("Rush-Results-*.zip")
    with zipfile.ZipFile(archive) as zf:
        assert zf.namelist() == ["plan.json"]


def test_portable_recovery_from_empty_host(tmp_path, monkeypatch):
    import zipfile

    fixture = _load("portable_fixture", TOOLS / "test-testos-real-path-validation.py")
    kit = _load("portable", TOOLS / "livedev-portable.py")
    usb = tmp_path / "returned USB"
    run = fixture.make_valid_run_dir(usb / "testos-results")
    for name in kit.CONTRACT:
        shutil.copyfile(run / name, usb / name)
    home = tmp_path / "fresh"
    home.mkdir()
    for key in ("LOCALAPPDATA", "XDG_DATA_HOME", "HOME", "USERPROFILE"):
        monkeypatch.setenv(key, str(home))
    digest = hashlib.sha256((usb / "run-intent.json").read_bytes()).hexdigest()
    out = home / "output"
    result = kit.recover(usb, out, expect=digest)
    with zipfile.ZipFile(result) as archive:
        assert sorted(archive.namelist()) == sorted(p.name for p in run.iterdir())
        assert archive.read("plan.json") == (usb / "plan.json").read_bytes()
    assert not list(home.rglob("*checkpoint*"))
    failure = home / "blocked"
    with pytest.raises(ValueError, match="digest"):
        kit.recover(usb, failure, expect="0" * 64)
    with pytest.raises(ValueError, match="outside"):
        kit.recover(usb, usb / "output")
    with pytest.raises(ValueError, match="Unsafe"):
        kit.recover(usb, failure, "../test-run")
    other = run.with_name("other")
    shutil.copytree(run, other)
    with pytest.raises(ValueError, match="Multiple"):
        kit.recover(usb, failure)
    (other / "run-intent.json").write_bytes(b"{}")
    (run / "hardware-inventory.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="Unexpected"):
        kit.recover(usb, failure)
    (run / "hardware-inventory.json").unlink()
    (run / "bench-a.json").write_bytes(b"{}")
    with pytest.raises(subprocess.CalledProcessError):
        kit.recover(usb, failure)
    (usb / "plan.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="plan.json"):
        kit.recover(usb, failure)
    assert not failure.exists()


def test_portable_hidden_partition_cleanup_and_exit(tmp_path):
    _run_kit(tmp_path, r"""
$src = Get-Content -Raw ./tools/livedev-bootstrap.ps1
$body = $src.Substring($src.IndexOf('function Recover-Portable'))
. ([scriptblock]::Create($body.Substring(0, $body.IndexOf('# --- Dispatch'))))
function Ensure-Repo {}
function Get-Disk { @{Number=2;BusType='USB';IsSystem=$false;IsBoot=$false} }
function Get-Partition { @{PartitionNumber=1;GptType='{c12a7328-f81f-11d2-ba4b-00a0c93ec93b}'} }
function Add-PartitionAccessPath { $script:mounted = $true }
function Remove-PartitionAccessPath { $script:mounted = $false }
function Read-Host { return '' }
function Invoke-Python {
    if (!$script:mounted -or $args[1] -ne '--recover') { throw 'wrong dispatch' }
    $global:LASTEXITCODE = $status
}
$env:TEMP = $env:LOCALAPPDATA
$status = 1
try { Recover-Portable; throw 'ignored failure' } catch {
    if ($_.Exception.Message -notlike 'No verified export*') { throw }
}
if ($script:mounted) { throw 'mount leaked' }
$status = 0
Recover-Portable
if ($script:mounted) { throw 'mount leaked' }
""")


def test_baseline_preview_reports_unresolved_milestones_separately(tmp_path):
    release = tmp_path / "release"
    release.mkdir()
    (tmp_path / "VERSION").write_text("0.7.0")
    (release / "milestones.toml").write_text("""
[[milestone]]
version = "test"
[[milestone.criteria_status]]
criterion = "battery performance"
verified = false
note = "hardware gate"
[[milestone.criteria_status]]
criterion = "already passed"
verified = true
note = "hardware gate"
""")
    plan, pending = tmp_path / "plan.json", tmp_path / "pending.json"
    subprocess.run([
        sys.executable, str(TOOLS / "rush-autopilot"), "plan", "--repo", str(tmp_path),
        "--fake-sys", str(tmp_path), "--dry-run", "--baseline-only", "--output", str(plan),
        "--pending-hardware", str(pending),
    ], check=True, cwd=ROOT)
    assert json.loads(plan.read_bytes())["open_criteria"] == []
    assert json.loads(pending.read_bytes()) == [
        {"milestone": "test", "criterion": "battery performance", "requires_slot": "laptop"}
    ]


def _readme_quick_command():
    section = (ROOT / "README.md").read_text(encoding="utf-8").split("### Windows\n", 1)[1].split("### Linux", 1)[0]
    return section.split("```powershell\n", 1)[1].split("```", 1)[0]


def test_windows_first_run_verifies_the_download_before_quick():
    command = _readme_quick_command()
    digest = hashlib.sha256((TOOLS / "livedev-windows.ps1").read_bytes()).hexdigest()
    assert command.index("Invoke-WebRequest") < command.index("SHA256]::Create") < command.index(digest)
    assert command.index(digest) < command.index("& $file -Mode Quick") < command.rindex("finally")
    assert "ExecutionPolicy" not in command and "Expand-Archive" not in command


@pytest.mark.skipif(os.name != "nt", reason="needs Windows PowerShell")
@pytest.mark.parametrize("case", ["success", "corrupt", "blocked", "offline"])
def test_windows_readme_quick_command(tmp_path, case):
    fixture = tmp_path / "test command.ps1"
    script = r"""
$env:TEMP = $env:LOCALAPPDATA
function Invoke-WebRequest([switch]$UseBasicParsing, $Uri, $OutFile) {
    if ($env:CASE -eq 'offline') { throw 'No connection' }
    if ($env:CASE -eq 'blocked') { throw [System.Management.Automation.PSSecurityException]::new('blocked') }
    Copy-Item ./tools/livedev-windows.ps1 -Destination $OutFile
    if ($env:CASE -eq 'corrupt') { Add-Content -LiteralPath $OutFile -Value '# changed' }
}
function Get-CimInstance($class) {
    [pscustomobject]@{Name='Test model'; TotalPhysicalMemory=8GB; BuildNumber=22631
        Architecture=9; NumberOfLogicalProcessors=4}
}
function Read-Host { throw 'unexpected menu' }
function Get-Disk { throw 'unexpected disk access' }
""" + _readme_quick_command()
    fixture.write_text(script, encoding="ascii")
    run = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-File", str(fixture)],
        env={**os.environ, "LOCALAPPDATA": str(tmp_path), "CASE": case},
        cwd=ROOT, capture_output=True, text=True, timeout=45,
    )
    assert not list(tmp_path.glob("Rush-*.ps1"))
    reports = list((tmp_path / "Rush" / "Reports").glob("*.json"))
    output = run.stdout + run.stderr
    if case == "success":
        assert run.returncode == 0 and len(reports) == 1, output
        assert "Rush hardware report" in output and "Done." in output
        assert json.loads(reports[0].read_bytes())["cpu"] == "Test model"
    else:
        assert not reports and "Done." not in output
        assert {"corrupt": "failed verification", "blocked": "Windows blocked", "offline": "No connection"}[case] in output
