#!/usr/bin/env python3
"""Render the small, practical README section from live repository truth."""

from __future__ import annotations

import argparse
import difflib
import sys
import tomllib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
README_PATH = ROOT / "README.md"
MANIFEST_PATH = ROOT / "docs" / "frontpage" / "project.toml"
LEDGER_PATH = ROOT / "docs" / "plans" / "optid-package-status.toml"
VERSION_PATH = ROOT / "VERSION"
PROFILES_PATH = ROOT / "mkosi" / "mkosi.profiles"

START_MARKER = "<!-- RUSH_FRONTPAGE:START -->"
END_MARKER = "<!-- RUSH_FRONTPAGE:END -->"


class FrontpageError(ValueError):
    """The canonical front-page inputs are missing or inconsistent."""


def _load_toml(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise FrontpageError(f"cannot load {path.relative_to(ROOT)}: {exc}") from exc


def _manifest() -> dict[str, Any]:
    data = _load_toml(MANIFEST_PATH)
    if data.get("schema_version") != 2:
        raise FrontpageError("docs/frontpage/project.toml must use schema_version = 2")

    commands = data.get("command")
    if not isinstance(commands, list) or not commands:
        raise FrontpageError("front-page manifest must define at least one [[command]]")

    seen: set[str] = set()
    required = {"id", "title", "platform", "language", "command", "targets", "note"}
    for item in commands:
        missing = sorted(required - set(item))
        if missing:
            raise FrontpageError(f"front-page command is missing: {', '.join(missing)}")
        command_id = str(item["id"])
        if command_id in seen:
            raise FrontpageError(f"duplicate front-page command id: {command_id}")
        seen.add(command_id)
        targets = item["targets"]
        if not isinstance(targets, list) or not targets:
            raise FrontpageError(f"{command_id}: targets must be a non-empty list")
        command_text = str(item["command"])
        for target in targets:
            target_path = ROOT / str(target)
            if not target_path.is_file():
                raise FrontpageError(f"{command_id}: target does not exist: {target}")
            if str(target) not in command_text:
                raise FrontpageError(
                    f"{command_id}: command does not reference declared target: {target}"
                )

    for name, target in data.get("links", {}).items():
        if not (ROOT / str(target)).is_file():
            raise FrontpageError(f"link {name!r} does not exist: {target}")
    return data


def _ledger() -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    data = _load_toml(LEDGER_PATH)
    packages = data.get("package", [])
    by_id = {str(item.get("id")): item for item in packages if item.get("id")}
    for key in ("active_general", "active_safety"):
        if str(data.get(key, "")) not in by_id:
            raise FrontpageError(f"ledger {key} does not name a package")
    return data, by_id


def _editions() -> list[str]:
    if not PROFILES_PATH.is_dir():
        raise FrontpageError("mkosi/mkosi.profiles is missing")
    editions = sorted(
        path.parent.name for path in PROFILES_PATH.glob("*/mkosi.conf") if path.is_file()
    )
    if not editions:
        raise FrontpageError("no mkosi edition profiles found")
    return editions


def _status_lines() -> list[str]:
    manifest = _manifest()
    ledger, by_id = _ledger()
    version = VERSION_PATH.read_text(encoding="utf-8").strip()
    if not version:
        raise FrontpageError("VERSION is empty")

    general_id = str(ledger["active_general"])
    safety_id = str(ledger["active_safety"])
    incomplete = sorted(
        package_id
        for package_id, package in by_id.items()
        if package.get("status") == "merged_incomplete"
        and package_id not in {general_id, safety_id}
    )
    stage = str(manifest.get("project", {}).get("stage", "")).strip()

    lines = [
        "## Engineering status",
        "",
        "Generated from the version file, build profiles and package ledger.",
        "",
        "| Item | Current state |",
        "| --- | --- |",
        f"| Project stage | {stage} |",
        f"| Version | `{version}` |",
        (
            "| Active general repair | "
            f"{by_id[general_id]['title']} (`{general_id}`, `{by_id[general_id]['status']}`) |"
        ),
        (
            "| Active safety repair | "
            f"{by_id[safety_id]['title']} (`{safety_id}`, `{by_id[safety_id]['status']}`) |"
        ),
    ]
    if incomplete:
        lines.append(
            "| Other merged, incomplete packages | "
            + ", ".join(f"`{package_id}`" for package_id in incomplete)
            + " |"
        )
    links = manifest["links"]
    lines.extend(
        [
            (
                "| Build profiles | "
                + ", ".join(f"`{name}`" for name in _editions())
                + " |"
            ),
            (
                "| Safety architecture | "
                f"[Fail-passive design]({links['architecture']}) |"
            ),
            (
                f"| Canonical work state | "
                f"[optid package ledger]({links['ledger']}) |"
            ),
        ]
    )
    return lines


def windows_check() -> str:
    """Keep the pinned download and expected bytes independent of the live default branch."""
    revision = "11edcf92a7c78c8bed1590c45c560073386f09a1"
    digest = "9be495291ed2e3036ca7df51c4671b22897bd00a73a40ae772a28e3021abc91a"
    return "\n".join([
        "& {",
        "  $ErrorActionPreference = 'Stop'",
        "  $file = Join-Path $env:TEMP ('Rush-' + [guid]::NewGuid() + '.ps1')",
        "  try {",
        f"    $url = 'https://raw.githubusercontent.com/Nan0pk/Rush-linux/{revision}/tools/livedev-windows.ps1'",
        "    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $file",
        "    $sha = [Security.Cryptography.SHA256]::Create()",
        "    try { $hash = [BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($file))).Replace('-', '') } finally { $sha.Dispose() }",
        f"    if ($hash -ne '{digest}') {{ throw 'Download failed verification. Stopping.' }}",
        "    & $file -Mode Quick",
        "  } catch [System.Management.Automation.PSSecurityException] {",
        "    throw 'Windows blocked the check. Leave security settings unchanged. Open System Information to view hardware.'",
        "  } finally { Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue }",
        "}",
    ])


def render_section() -> str:
    manifest = _manifest()
    commands = manifest["command"]
    links = manifest["links"]
    by_id = {item["id"]: item for item in commands}
    if not {"preview-linux", "livedev-posix", "livedev-windows"} <= by_id.keys():
        raise FrontpageError("missing a required LiveDev entry point")
    preview = by_id["preview-linux"]
    lines = [
        "## Check your PC without installing Rush",
        "",
        "[Windows](#windows) · [Linux](#command-preview-linux) · [What does the preview tell me?](#what-you-can-test)",
        "",
        "Rush LiveDev, the preview tool, lists your hardware and saves a report on your PC. It runs without administrator access, "
        "a USB drive or a reboot. It won’t change power settings, run benchmarks or upload your report.",
        "",
        "### Windows",
        "",
        "**You’ll get a list of your processor, memory, graphics, battery and Windows build.** "
        "This won’t install Rush, test Linux compatibility or make your PC faster.",
        "",
        "Open **Start**, type **Windows PowerShell** and open it normally. "
        "Copy the whole block below, paste it and press **Enter**.",
        "It downloads one script from GitHub, verifies it, "
        "runs the hardware check and removes the script. No ZIP, menu or administrator access.",
        "",
        "```powershell",
        windows_check(),
        "```",
        "",
        "**You’re done** when you see `Rush hardware report` followed by `Done.` "
        r"Close the window whenever you’re ready. Your copy stays in `%LOCALAPPDATA%\Rush\Reports`.",
        f"If Windows blocks scripts, leave your security settings alone. [Windows help]({links['windows']})",
        "",
        '<a id="command-preview-linux"></a>',
        "### Linux",
        "",
        f"With {preview['platform'].removeprefix('Linux with ')}, open a terminal in a folder "
        "that doesn’t already contain `Rush-linux`. Paste the whole block.",
        "",
        f"```{preview['language']}",
        preview["command"],
        "```",
        "",
        preview["note"],
        "For advanced testing only, [review the Linux and macOS setup script](tools/livedev-bootstrap.sh).",
        "",
        "If you see `ambiguous`, Rush couldn’t tell which type of PC you have. You can still read the report.",
        "The remaining hardware tests describe what the project needs to measure. They aren’t failures on your PC.",
        "",
        "## What you can test",
        "",
        "The report tells you what hardware Rush detected. It can’t predict how fast your PC will feel. "
        "To explore how Rush makes decisions, "
        "read [how the power manager works](docs/adaptive-engine.md).",
        "On a Rush system the power manager (`optid`) starts in dry-run mode. It records what it would change",
        "and leaves the settings alone. [Performance and battery gains still need testing](docs/testing-and-benchmarks.md).",
        "",
        f"> **Do not flash the [v0.7.0-beta.4 USB image]({links['releases']}).** "
        "It’s missing two files needed to verify the download. The Windows check does not use this image.",
        "",
        "<details>",
        "<summary>For developers and testers — build commands, USB testing and project status</summary>",
        "",
        "[Current development priorities](docs/plans/current-work.md)",
        "",
        "## Advanced commands",
        "",
        f"Already have the source? Open [`tools/livedev-windows.cmd`]({links['launcher']}) for "
        "**Quick Windows inventory** or choose **6** for the test plan with Git and Python 3.11+.",
        "",
        f"[Recover test results]({links['portable']}) · [Testing guide]({links['runbook']}) · "
        f"[Build instructions]({links['build']}) · [Roadmap](ROADMAP.md)",
        "",
        "The current USB boot backend is testOS. Its v0.7.0-beta.4 release lacks `testos-image-commit.txt` and `testos-version.txt`. "
        "Keep verification enabled. Review scripts before running them with elevated privileges.",
        "",
    ]
    advanced = [item for item in commands if item != preview]
    lines.append(" · ".join(f"[{item['title']}](#command-{item['id']})" for item in advanced))
    for item in advanced:
        lines.extend([
            "",
            f'<a id="command-{item["id"]}"></a>',
            f"### {item['title']}",
            "",
            f"**{item['platform']}**",
            "",
            item["note"],
            "",
            f"```{item['language']}",
            str(item["command"]),
            "```",
        ])
    lines.append("")
    lines.extend(_status_lines())
    lines.extend(["", "</details>"])
    return "\n".join(lines).rstrip() + "\n"


def _split(readme: str) -> tuple[str, str, str]:
    start = readme.find(START_MARKER)
    end = readme.find(END_MARKER)
    if start < 0 or end < 0 or end < start:
        raise FrontpageError("README.md is missing the generated front-page markers")
    before = readme[:start]
    generated = readme[start + len(START_MARKER) : end]
    after = readme[end + len(END_MARKER) :]
    return before, generated, after


def render_full_readme() -> str:
    current = README_PATH.read_text(encoding="utf-8")
    before, _generated, after = _split(current)
    return f"{before}{START_MARKER}\n{render_section()}\n{END_MARKER}{after}"


def check() -> int:
    current = README_PATH.read_text(encoding="utf-8")
    expected = render_full_readme()
    if current == expected:
        print("OK: README practical guide matches repository truth.")
        return 0
    print("ERROR: README practical guide is stale.", file=sys.stderr)
    print("Run: python3 tools/render-frontpage.py --write", file=sys.stderr)
    diff = difflib.unified_diff(
        current.splitlines(),
        expected.splitlines(),
        fromfile="README.md",
        tofile="README.md (expected)",
        lineterm="",
    )
    print("\n".join(diff), file=sys.stderr)
    return 1


def write() -> int:
    README_PATH.write_text(render_full_readme(), encoding="utf-8")
    print("OK: README practical guide regenerated.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.check:
            return check()
        if args.write:
            return write()
        print(render_section(), end="")
        return 0
    except FrontpageError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
