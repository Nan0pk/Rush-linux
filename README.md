<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
    <img src="docs/assets/banner-light.svg" alt="Rush Linux — adaptive power and performance for Arch" width="720">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/Nan0pk/Rush-linux/actions/workflows/ci.yml"><img src="https://github.com/Nan0pk/Rush-linux/actions/workflows/ci.yml/badge.svg?branch=main" alt="Repository checks"></a>
  <a href="docs/livedev/downloads.md"><img src="https://img.shields.io/badge/stage-early_beta-b45309?style=flat-square" alt="Early beta"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue?style=flat-square" alt="Apache 2.0"></a>
</p>

**Rush Linux** is an Arch-based operating system that adjusts power and performance
to the work your computer is doing. You can inspect its decisions before allowing
hardware changes. The project is in early beta.

<!-- RUSH_FRONTPAGE:START -->
## Start with Rush LiveDev

[**Windows**](#windows) · [**Linux**](#command-preview-linux) · [**Downloads**](docs/livedev/downloads.md) · [**Contribute**](CONTRIBUTING.md)

Both previews run without administrator access, a USB drive or a reboot.

> **USB preparation is blocked for [testOS v0.7.0-beta.4](https://github.com/Nan0pk/Rush-linux/releases/tag/v0.7.0-beta.4).** The image lacks `testos-image-commit.txt` and `testos-version.txt`. Keep verification enabled. The source ZIP below is for the tools.

### Windows

1. [Download the source ZIP](https://github.com/Nan0pk/Rush-linux/archive/refs/heads/main.zip) and choose **Extract All**.
2. Open `tools/livedev-windows.cmd` and press **Enter** for the offline inventory. No Git or Python required.
3. Open `%LOCALAPPDATA%\Rush\Reports` to review your JSON. For a test plan, run the launcher again and choose **6** with Git and Python 3.11+.

<a id="command-preview-linux"></a>
### Linux

Requires Linux with Git and Python 3.11+.

```sh
git clone --depth 1 https://github.com/Nan0pk/Rush-linux.git && cd Rush-linux && python3 tools/livedev-portable.py
```

Start in a new directory. The inventory, baseline plan and pending hardware tests go to `~/Rush-Reports`. Nothing is uploaded.

[Recover results on another PC](docs/livedev/portable.md) · [Windows menu guide](docs/livedev/windows-validation.md) · [Advanced bootstrap](#command-livedev-posix) · [Review the script](tools/livedev-bootstrap.sh)

## How Rush adapts

A video call and a background build can compete for CPU time. The `optid` daemon classifies the workload and explains which settings it would change. In dry-run mode it logs that decision without applying it.

![CPU pressure, power and thermal readings inform workload classification. Dry runs log proposals. Explicit apply mode checks limits before writing and records the outcome.](docs/assets/control-loop.svg)

## What you can test

| Task | What to expect |
| --- | --- |
| Hardware inventory | Local report of the machine running the preview. |
| Baseline planning | Lists proposed tests. No benchmark runs during preview. |
| USB recovery | Checks returned files and exports a local ZIP. A saved intent digest adds an independent check. |
| Hardware control | Experimental. Use a dedicated test machine for `--apply`. |

### Performance and battery evidence

The project still needs verified mixed-load comparisons on two machines and battery measurements on a laptop. A successful build or VM boot does not establish a performance gain.

[Measurement method](docs/testing-and-benchmarks.md) · [Hardware support](docs/hardware-support.md) · [Roadmap](ROADMAP.md)

## Advanced commands

Use a trusted checkout. Review scripts before running them with elevated privileges. The current USB boot backend is testOS.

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

<!-- RUSH_FRONTPAGE:END -->

## Learn more and contribute

| Goal | Start here |
| --- | --- |
| Understand how policies work | [Adaptive engine](docs/adaptive-engine.md) · [Architecture](docs/architecture.md) |
| Test on hardware or in a VM | [Portable testing](docs/livedev/portable.md) · [Operator runbook](docs/livedev/OPERATOR_RUNBOOK.md) |
| Build an image | [Build system](docs/build-system.md) · [Source and packaging](docs/how-rush-is-built.md) |
| Choose a task | [Current work](docs/plans/current-work.md) · [Implementation status](docs/IMPLEMENTATION_STATUS.md) |
| Help improve Rush | [Contributor guide](CONTRIBUTING.md) · [Report a bug](https://github.com/Nan0pk/Rush-linux/issues/new/choose) · [Ask a question](https://github.com/Nan0pk/Rush-linux/discussions) |

[Documentation index](docs/SUMMARY.md) · [Security policy](SECURITY.md) · [Apache 2.0 license](LICENSE)
