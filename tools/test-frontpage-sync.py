#!/usr/bin/env python3
"""Tests for the practical README generator and documentation-impact gate."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent


def _load(name: str, path: Path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    loader.exec_module(module)
    return module


frontpage = _load("render_frontpage", TOOLS / "render-frontpage.py")
docs_impact = _load("check_docs_impact", TOOLS / "check-docs-impact.py")


def test_generated_output_is_deterministic():
    assert frontpage.render_section() == frontpage.render_section()


def test_manifest_commands_point_to_real_targets():
    manifest = frontpage._manifest()
    for item in manifest["command"]:
        assert item["targets"]
        for target in item["targets"]:
            assert (ROOT / target).is_file()
            assert target in item["command"]


def test_generated_status_comes_from_live_sources():
    output = frontpage.render_section()
    ledger, packages = frontpage._ledger()
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    assert f"`{version}`" in output
    assert f"`{ledger['active_general']}`" in output
    assert f"`{ledger['active_safety']}`" in output
    for package_id, package in packages.items():
        if package["status"] == "merged_incomplete":
            assert f"`{package_id}`" in output


def test_generated_status_lists_every_build_profile():
    output = frontpage.render_section()
    for edition in frontpage._editions():
        assert f"`{edition}`" in output


def test_generated_command_index_has_stable_targets():
    output = frontpage.render_section()
    for item in frontpage._manifest()["command"]:
        target = f"command-{item['id']}"
        assert f"(#{target})" in output
        assert f'<a id="{target}"></a>' in output


def test_readme_command_links_have_targets():
    readme = frontpage.README_PATH.read_text(encoding="utf-8")
    links = set(re.findall(r"\(#(command-[^)]+)\)", readme))
    targets = set(re.findall(r'<a id="(command-[^"]+)"></a>', readme))
    assert links
    assert links <= targets


def test_readme_is_in_sync():
    assert frontpage.check() == 0


def test_check_detects_stale_generated_block(tmp_path, monkeypatch):
    source = frontpage.README_PATH.read_text(encoding="utf-8")
    stale = source.replace(
        frontpage.START_MARKER,
        frontpage.START_MARKER + "\nSTALE",
        1,
    )
    candidate = tmp_path / "README.md"
    candidate.write_text(stale, encoding="utf-8")
    monkeypatch.setattr(frontpage, "README_PATH", candidate)
    assert frontpage.check() == 1


def test_write_repairs_stale_generated_block(tmp_path, monkeypatch):
    source = frontpage.README_PATH.read_text(encoding="utf-8")
    candidate = tmp_path / "README.md"
    candidate.write_text(source.replace(frontpage.END_MARKER, "STALE\n" + frontpage.END_MARKER), encoding="utf-8")
    monkeypatch.setattr(frontpage, "README_PATH", candidate)
    assert frontpage.write() == 0
    assert frontpage.check() == 0


def test_docs_impact_recognizes_user_facing_paths():
    for path in (
        "tools/livedev-next",
        "packaging/systemd/rush-livedev-test.service",
        "mkosi/mkosi.profiles/livedev/mkosi.conf",
        ".github/workflows/ci.yml",
    ):
        assert docs_impact._match_any(path, docs_impact.USER_FACING_PATTERNS)


def test_frontpage_manifest_is_a_docs_update():
    assert docs_impact._match_any(
        "docs/frontpage/project.toml",
        docs_impact.DOCS_SATISFYING_PATTERNS,
    )


def test_docs_impact_rejects_user_change_without_docs(monkeypatch):
    monkeypatch.setattr(
        docs_impact,
        "_changed_files",
        lambda base, head: ["tools/rush-livedev-runner"],
    )
    code, message = docs_impact.check("HEAD", "HEAD")
    assert code == 1
    assert "user-facing" in message.lower()


def test_docs_impact_accepts_user_change_with_docs(monkeypatch):
    monkeypatch.setattr(
        docs_impact,
        "_changed_files",
        lambda base, head: ["tools/rush-livedev-runner", "README.md"],
    )
    assert docs_impact.check("HEAD", "HEAD")[0] == 0


def test_low_privilege_routes_before_advanced_commands():
    readme = frontpage.render_section()
    first, advanced = readme.split("## Advanced commands")
    assert "tools/livedev-windows.cmd" in advanced
    assert "livedev-windows.ps1" in first and "-Mode Quick" in first
    assert "tools/livedev-portable.py" in first
    assert all(word not in first for word in ("sudo ", "ExecutionPolicy", "as Administrator"))
    assert "bash tools/rush-host-bench.sh --help" in advanced
    assert not re.search(r"curl[^\n]*\|\s*sudo", readme)
    assert readme.index("## Engineering status") > readme.index("## What you can test")
    launcher = (TOOLS / "livedev-windows.ps1").read_text()
    for key, mode in (("1", "Quick"), ("4", "Results"), ("5", "Portable"), ("6", "Preview")):
        assert f"'{key}' {{'{mode}'}}" in launcher
    assert "choose **6**" in advanced and "choose **6**" not in first


def test_download_guidance_and_book_navigation():
    docs = ROOT / "docs"
    summary = (docs / "SUMMARY.md").read_text()
    assert re.findall(r"^- .*?\((.*?)\)", summary, re.MULTILINE)[0] == "start.md"
    for page in ("start.md", "livedev/downloads.md", "livedev/portable.md", "livedev/windows-validation.md"):
        assert f"({page})" in summary
        assert (docs / page).is_file()
    for path in (frontpage.README_PATH, docs / "livedev/downloads.md",
                 ROOT / ".github/workflows/release-testos.yml"):
        content = path.read_text(encoding="utf-8")
        for required in ("testos-image-commit.txt", "testos-version.txt"):
            assert required in content
    assert "v0.7.0-beta.4" in (docs / "livedev/downloads.md").read_text()
    for page in (frontpage.README_PATH, docs / "start.md"):
        for url in re.findall(r"!?\[.*?\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            if not url.startswith(("https://", "#")):
                assert (page.parent / url.split("#")[0]).is_file(), url


def test_boot_instructions_preserve_secure_boot():
    for path in ("testos/install.sh", "tools/livedev-bootstrap.sh", "docs/livedev/OPERATOR_RUNBOOK.md"):
        text = (ROOT / path).read_text(encoding="utf-8").lower()
        assert "disable secure boot" not in text
        assert "leave secure boot unchanged" in text


def test_installer_streams_before_input_and_retains_status():
    import select
    import subprocess

    if sys.platform != "linux":
        return
    bootstrap = (TOOLS / "livedev-bootstrap.sh").read_text()
    fn = bootstrap.split("stream_installer() {", 1)[1].split("\n}", 1)[0]
    script = """set -eo pipefail
sudo() {
    printf 'USB identity / confirm? '
    read -r answer
    if [[ $answer != yes ]]; then return 9; fi
    echo TESTOS_USB_DEVICE
}
stream_installer() {
""" + fn + """
}
output="$(stream_installer)"
echo "$output"
"""
    for reply, status in ((b"no\n", 9), (b"yes\n", 0)):
        with subprocess.Popen(
            ["bash", "-c", script], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ) as child:
            try:
                assert select.select([child.stderr], [], [], 5)[0]
                assert child.stderr.read1(100) == b"USB identity / confirm? "
                stdout, _ = child.communicate(reply, timeout=5)
                assert child.returncode == status
                assert (b"TESTOS_USB_DEVICE" in stdout) == (status == 0)
            finally:
                if child.poll() is None:
                    child.kill()


def test_disk_selection_only_uses_kernel_name():
    import subprocess

    if sys.platform != "linux":
        return
    installer = (ROOT / "testos/install.sh").read_text()
    fn = installer.split("select_usb_device() {", 1)[1].split("\n}", 1)[0]
    script = """set -eu
die() { exit 7; }
log() { :; }
lsblk() { printf '%s\\n' "$ROWS"; }
read_tty() { printf -v "$2" '%s' "$PICK"; }
select_usb_device() {
""" + fn + """
}
ROWS='NAME="sdb" SIZE="1024" RM="1" TRAN="usb" MODEL="Test drive" VENDOR="Demo"'
select_usb_device
[[ $DEVICE == /dev/sdb ]]
ROWS+=$'\\nNAME="sdc" SIZE="2048" RM="1" TRAN="usb" MODEL="Second" VENDOR="Test"'
PICK=2
select_usb_device
[[ $DEVICE == /dev/sdc ]]
PICK=0
if (select_usb_device); then exit 2; fi
ROWS='NAME="../bad" RM="1" TRAN="usb"'
if (select_usb_device); then exit 3; fi
"""
    subprocess.run(["bash", "-c", script], check=True, timeout=5)


def test_first_visit_instructions_match_real_reports():
    page = frontpage.render_section()
    preview, details = page.split("<details>", 1)
    assert "## Advanced commands" in details and details.rstrip().endswith("</details>")
    for path, markers in (
        ("livedev-windows.ps1", ("Rush hardware report", "Done.")),
        ("livedev-portable.py", ("Local inventory and preview only", "hardware-inventory.json", "plan.json")),
    ):
        script = (TOOLS / path).read_text(encoding="utf-8")
        for marker in markers:
            assert marker in preview and marker in script
