<p align="center"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
    <img src="docs/assets/banner-light.svg" alt="Rush Linux — adaptive power and performance for Arch" width="720">
</picture></p>

## About Rush Linux

Rush Linux is an experimental operating system based on Arch Linux. It aims to keep your PC responsive during busy moments and save power when it’s idle, without making you switch power profiles.

Imagine taking a video call while exporting a movie. Rush aims to keep the call smooth, then give the export more processing time once you hang up. Its power manager can already show the settings it would change and explain why.

**Early beta.** Keep your everyday operating system. Today you can get a hardware report on Windows or preview a test plan on Linux. Neither option installs or boots Rush.

<!-- RUSH_FRONTPAGE:START -->
## Check your PC without installing Rush

[Windows](#windows) · [Linux](#command-preview-linux) · [What does the preview tell me?](#what-you-can-test)

Rush LiveDev, the preview tool, lists your hardware and saves a report on your PC. It runs without administrator access, a USB drive or a reboot. It won’t change power settings, run benchmarks or upload your report.

### Windows

**You’ll get a list of your processor, memory, graphics, battery and Windows build.** This won’t install Rush, test Linux compatibility or make your PC faster.

Open **Start**, type **Windows PowerShell** and open it normally. Copy the whole block below, paste it and press **Enter**.
It downloads one script from GitHub, verifies it, runs the hardware check and removes the script. No ZIP, menu or administrator access.

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $file = Join-Path $env:TEMP ('Rush-' + [guid]::NewGuid() + '.ps1')
  try {
    $url = 'https://raw.githubusercontent.com/Nan0pk/Rush-linux/11edcf92a7c78c8bed1590c45c560073386f09a1/tools/livedev-windows.ps1'
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $file
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $hash = [BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($file))).Replace('-', '') } finally { $sha.Dispose() }
    if ($hash -ne '9be495291ed2e3036ca7df51c4671b22897bd00a73a40ae772a28e3021abc91a') { throw 'Download failed verification. Stopping.' }
    & $file -Mode Quick
  } catch [System.Management.Automation.PSSecurityException] {
    throw 'Windows blocked the check. Leave security settings unchanged. Open System Information to view hardware.'
  } finally { Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue }
}
```

**You’re done** when you see `Rush hardware report` followed by `Done.` Close the window whenever you’re ready. Your copy stays in `%LOCALAPPDATA%\Rush\Reports`.
If Windows blocks scripts, leave your security settings alone. [Windows help](docs/livedev/windows-validation.md)

<a id="command-preview-linux"></a>
### Linux

With Git and Python 3.11+, open a terminal in a folder that doesn’t already contain `Rush-linux`. Paste the whole block.

```sh
git clone --depth 1 https://github.com/Nan0pk/Rush-linux.git &&
cd Rush-linux &&
python3 tools/livedev-portable.py
```

Look for `Local inventory and preview only` followed by a folder under `~/Rush-Reports`. Open `hardware-inventory.json` for your hardware details or `plan.json` for the proposed tests.
For advanced testing only, [review the Linux and macOS setup script](tools/livedev-bootstrap.sh).

If you see `ambiguous`, Rush couldn’t tell which type of PC you have. You can still read the report.
The remaining hardware tests describe what the project needs to measure. They aren’t failures on your PC.

## What you can test

The report tells you what hardware Rush detected. It can’t predict how fast your PC will feel. To explore how Rush makes decisions, read [how the power manager works](docs/adaptive-engine.md).
On a Rush system the power manager (`optid`) starts in dry-run mode. It records what it would change
and leaves the settings alone. [Performance and battery gains still need testing](docs/testing-and-benchmarks.md).

> **Do not flash the [v0.7.0-beta.4 USB image](docs/livedev/downloads.md).** It’s missing two files needed to verify the download. The Windows check does not use this image.

<details>
<summary>For developers and testers — build commands, USB testing and project status</summary>

[Current development priorities](docs/plans/current-work.md)

## Advanced commands

Already have the source? Open [`tools/livedev-windows.cmd`](tools/livedev-windows.cmd) for **Quick Windows inventory** or choose **6** for the test plan with Git and Python 3.11+.

[Recover test results](docs/livedev/portable.md) · [Testing guide](docs/livedev/OPERATOR_RUNBOOK.md) · [Build instructions](docs/build-system.md) · [Roadmap](ROADMAP.md)

The current USB boot backend is testOS. Its v0.7.0-beta.4 release lacks `testos-image-commit.txt` and `testos-version.txt`. Keep verification enabled. Review scripts before running them with elevated privileges.

[Advanced LiveDev for Linux and macOS](#command-livedev-posix) · [Advanced LiveDev for Windows](#command-livedev-windows) · [Inspect the host benchmark](#command-host-benchmark) · [Start a clean development task](#command-start-development) · [Run every check relevant to a change](#command-verify-change) · [Build the LiveDev image](#command-build-livedev)

<a id="command-livedev-posix"></a>
### Advanced LiveDev for Linux and macOS

**Linux / macOS**

Before running the one-liner, [review the script](tools/livedev-bootstrap.sh). Smart mode can select a VM, result collection or USB preparation. USB preparation erases the selected drive after confirmation.

```sh
curl -fsSL https://raw.githubusercontent.com/Nan0pk/Rush-linux/main/tools/livedev-bootstrap.sh -o livedev-bootstrap.sh && bash livedev-bootstrap.sh
```

<a id="command-livedev-windows"></a>
### Advanced LiveDev for Windows

**Windows PowerShell (Administrator)**

Before running as Administrator, [review the script](tools/livedev-bootstrap.ps1). Use the Windows launcher above for a standard-user preview. This advanced path can offer to erase a USB.

```powershell
curl.exe -fL -o livedev-bootstrap.ps1 https://raw.githubusercontent.com/Nan0pk/Rush-linux/main/tools/livedev-bootstrap.ps1; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; powershell -ExecutionPolicy Bypass -File .\livedev-bootstrap.ps1
```

<a id="command-host-benchmark"></a>
### Inspect the host benchmark

**Linux**

From a checkout, display help only. A real run requires root, can stop power services and runs experimental `optid --apply`. Use a dedicated test machine.

```sh
bash tools/rush-host-bench.sh --help
```

<a id="command-start-development"></a>
### Start a clean development task

**Cloned repository**

Creates a work branch when needed and runs the fast starting-state checks.

```sh
bash tools/start-work.sh "short task description"
```

<a id="command-verify-change"></a>
### Run every check relevant to a change

**Cloned repository**

Uses the same change-aware check runner as CI and does not commit or push.

```sh
bash tools/finish-work.sh --dry-run
```

<a id="command-build-livedev"></a>
### Build the LiveDev image

**Supported Linux build host**

Requires Rust, mkosi, and the host dependencies listed in the build documentation.

```sh
sudo bash tools/build-mkosi-image.sh --edition livedev
```

## Engineering status

Generated from the version file, build profiles and package ledger.

| Item | Current state |
| --- | --- |
| Project stage | Early beta. Automatic hardware changes remain experimental. |
| Version | `0.7.0-beta.4` |
| Active general repair | Build thermal sensing and a pure budget model (`T1`, `merged_incomplete`) |
| Active safety repair | Complete runtime PM as a reconciled domain (`D1`, `next`) |
| Build profiles | `desktop`, `laptop`, `livedev`, `realtime-audio`, `server`, `testos` |
| Safety architecture | [Fail-passive design](docs/architecture/optid-d2-amendment.md) |
| Canonical work state | [optid package ledger](docs/plans/optid-package-status.toml) |

</details>

<!-- RUSH_FRONTPAGE:END -->

[Getting started](docs/start.md) · [Contribute](CONTRIBUTING.md) · [Report a problem](https://github.com/Nan0pk/Rush-linux/issues/new/choose) · [Security](SECURITY.md) · [Apache 2.0](LICENSE)
