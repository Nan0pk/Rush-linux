<p align="center"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
    <img src="docs/assets/banner-light.svg" alt="Rush Linux — adaptive power and performance for Arch" width="720">
</picture></p>

## About Rush Linux

Rush Linux is an experimental operating system based on Arch Linux. It aims to keep your PC responsive during busy moments and save power when it’s idle, without making you switch power profiles.

Imagine taking a video call while exporting a movie. Rush aims to keep the call smooth, then give the export more processing time once you hang up. Its power manager can already show the settings it would change and explain why.

**Early beta.** Keep your everyday operating system. You can preview a test plan on Windows or Linux without installing or booting Rush.

<!-- RUSH_FRONTPAGE:START -->
## Preview a test plan

Want to help test Rush? Rush LiveDev lists the tests planned for your PC and the measurements the project still needs. It reads hardware details locally. It won’t run benchmarks, change settings or upload results.

You’ll need Git and Python 3.11 or newer. Choose [Windows](#windows) or [Linux](#command-preview-linux). Each block downloads the source into a new `Rush-linux` folder and runs the same planner. No ZIP, USB drive, reboot or administrator access is needed.

### Windows

Paste this command into PowerShell. The planner starts only if the download succeeds.

```powershell
git clone --depth 1 https://github.com/Nan0pk/Rush-linux.git; if ($?) { python Rush-linux/tools/livedev-portable.py }
```

<a id="command-preview-linux"></a>
### Linux

Paste this block into a terminal.

```sh
git clone --depth 1 https://github.com/Nan0pk/Rush-linux.git &&
cd Rush-linux &&
python3 tools/livedev-portable.py
```

## What you can test

When you see `Local inventory and preview only`, you’re done. The path shown is a new folder under `Rush-Reports` in your home folder. Open `plan.json` for the proposed tests or `hardware-inventory.json` for hardware details.

**Already have the source?** From your trusted `Rush-linux` folder, run `python tools/livedev-portable.py` on Windows or `python3 tools/livedev-portable.py` on Linux.

| What you see | What it means |
| --- | --- |
| `ambiguous` | Rush couldn’t classify the PC. The inventory is still available. |
| `Unverified hardware gates` | These are tests the project still needs. Your PC hasn’t failed them. |
| `plan.json` | A proposed test list. No benchmarks have run. |

**Will Rush improve speed or battery life?** The report can’t predict that. [Performance and battery comparisons](docs/testing-and-benchmarks.md) are still in progress.

**How does Rush decide what to change?** On a Rush system, the [power manager](docs/adaptive-engine.md) starts in dry-run mode. It records which settings it would change and why, while leaving them alone.

> **Do not flash the [v0.7.0-beta.4 USB image](docs/livedev/downloads.md).** It’s missing two files needed to verify the download. The planner doesn’t use this image.

<details>
<summary>For developers and testers — build commands, USB testing and project status</summary>

[Current development priorities](docs/plans/current-work.md) · [Roadmap](ROADMAP.md) · [Hardware support](docs/hardware-support.md)

## Advanced commands

On Windows, open `tools/livedev-windows.cmd` in the source folder for [USB readiness and results recovery](docs/livedev/windows-validation.md).

[Recover test results](docs/livedev/portable.md) · [Testing guide](docs/livedev/OPERATOR_RUNBOOK.md) · [Build instructions](docs/build-system.md)

The current USB boot backend is testOS. Its v0.7.0-beta.4 release lacks `testos-image-commit.txt` and `testos-version.txt`. Keep verification enabled. Review scripts before running them with elevated privileges.

- [Advanced LiveDev for Linux and macOS](#command-livedev-posix)
- [Advanced LiveDev for Windows](#command-livedev-windows)
- [Inspect the host benchmark](#command-host-benchmark)
- [Start a clean development task](#command-start-development)
- [Run every check relevant to a change](#command-verify-change)
- [Build the LiveDev image](#command-build-livedev)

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

Before running as Administrator, [review the script](tools/livedev-bootstrap.ps1). Use the test plan above for a standard-user preview. This advanced path can offer to erase a USB.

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
