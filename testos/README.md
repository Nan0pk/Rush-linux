# testOS — Real-Hardware Benchmark Environment for Rush Linux

> **USB preparation is blocked for v0.7.0-beta.4.** Both image identity
> files are missing. [Check download readiness](../docs/livedev/downloads.md)
> and keep verification enabled.

testOS boots from a spare USB, runs benchmarks and writes results back to
the USB. Start with [Rush LiveDev on Windows or Linux](../docs/livedev/portable.md)
to prepare a matching test plan or recover results on another PC.

## How a run works

1. Prepare an expendable USB on a compatible workstation. LiveDev writes
   the verified image, run identity, plan and benchmark catalog.
2. Use the test PC's one-time boot menu. Choose tests at the console.
3. Keep the drive connected while results are saved. Preserve the drive
   if the run stops or a prompt asks you to format it.
4. Return to Windows or Linux and validate the results. Review the local
   files before deciding whether to share them.

## Implementation map

```
crates/testos/                      New Rust crate (workspace member)
├── Cargo.toml
├── src/
│   ├── lib.rs                      Shared library code
│   ├── catalog.rs                  Editable bench-list types
│   ├── results.rs                  Result schema (frozen at v1)
│   └── host.rs                     Host fingerprinting
├── bin/
│   ├── testos-launcher.rs          Host-side: build + write to USB
│   ├── testos-runner.rs            In-testOS: menu + run + reboot
│   └── testos-ingest.rs            Host-side: pull + format + commit
└── examples/
    └── show_menu.rs                Smoke test — prints the menu

testos/                             Top-level non-code assets
├── bench-list.toml                 The editable catalog of benchmarks
├── build-testos.sh                 Wraps tools/build-mkosi-image.sh for testOS
└── README.md                       This file

mkosi/mkosi.profiles/testos/
└── mkosi.conf                      Profile that adds benchmark tools + testOS units
```

The root `Cargo.toml` workspace `members` list now includes `crates/testos`.

## How to add a new benchmark

Open `testos/bench-list.toml` and add a new `[[benches]]` entry:

```toml
[[benches]]
id = "my-new-test"
name = "My New Test — description"
scenario = "server-throughput"      # or one of the other 4 scenarios
kind = "shell-numeric"              # or shell-json, shell-pass-fail, rushbench
command = "some-shell-command-that-prints-a-number"
estimated_seconds = 30
notes = "Optional notes shown in the menu."
```

Then `testos-launcher build` to bake it into the next USB image. No code changes required.

### Benchmark `kind` reference

| kind | What the runner expects |
|---|---|
| `shell-numeric` | The command's last non-empty line of stdout is the numeric result. Unit defaults to "numeric". |
| `shell-json` | The command writes `{"value": <number>, "unit": "<string>"}` to the file whose path is in `$TESTOS_RESULT_FILE`. |
| `shell-pass-fail` | Exit code is the only signal. 0 = pass, anything else = fail. No value captured. |
| `rushbench` | Calls `rushbench run ...` and parses the median from stdout. Full integration with rushbench's JSON output is a future enhancement. |

## The current benchmark catalog

9 benchmarks, total estimated runtime **3 minutes 40 seconds** on a typical machine. Covers two of the five manifest scenarios:

| Scenario | Benchmarks |
|---|---|
| `server-throughput` | fio seq read IOPS, fio seq write IOPS, iperf3 TCP throughput, PostgreSQL pgbench TPS, nginx RPS |
| `mixed-load-responsiveness` | PSI CPU avg10, PSI IO avg10, cyclictest max latency, foreground launch latency |

The remaining three scenarios (`laptop-battery`, `gaming-frame-time`, `realtime-audio`) are declared in the manifest but not yet wired into testOS — they need special hardware per machine. Add them as `[[benches]]` entries when hardware becomes available.

## Before booting

Back up the machine, unplug unrelated removable drives and verify the USB
model and capacity. Preparing the wrong drive destroys data. Test only on a
machine you can interrupt. An interrupted run may lack the evidence needed
for validation. Keep private diagnostics off public issues.

## Boot reliability (boot-reliability PR)

Previous real-hardware runs on the HP Victus exhibited two symptoms:

1. Early boot displayed ACPI/ACPI-table warnings.
2. The first boot stopped at something resembling a root shell; only after
   typing `reboot` did the next boot reach the testOS benchmark screen.

The boot-reliability PR addresses the root causes without hiding the
symptoms:

- **Bounded USB-discovery retry.** The `testos-usb-mount` helper now retries
  for a bounded window (default 30 s, clamped to [5, 300] s) using
  `udevadm settle` between attempts. There is no unbounded sleep. If the
  USB does not appear within the window, the helper exits non-zero and
  writes a discovery timeline to `/run/testos/usb-discovery-timeline.txt`
  (copied into `PRIVATE-DIAGNOSTICS/` for local post-mortem).
- **Runner Requires= the mount.** `testos-runner.service` now has
  `Requires=testos-usb-mount.service` (not just `Wants=`). A mount failure
  prevents the runner from starting, so it cannot race onto tty1 with an
  unmounted USB and fall through to a login prompt.
- **Getty race eliminated.** `getty@tty1.service` is masked in the image,
  and `testos-runner.service` declares `Conflicts=getty@tty1.service` as
  defense-in-depth. The runner owns tty1 exclusively.
- **Bounded startup + restart policy.** Both units have bounded
  `TimeoutStartSec=`. The runner restarts at most once on failure.
- **ACPI honesty.** testOS does NOT suppress ACPI output or add kernel
  suppression flags for aesthetics. The runner prints an operator-facing
  note explaining that firmware ACPI warnings are usually benign if boot
  continues. A boot-blocking ACPI failure is reported via the recovery
  screen with failure code `E101` (distinct from benign warnings).

### Recovery screen failure codes

| Code | Category | Meaning |
|------|----------|---------|
| E001 | USB not found | The USB partition (label RUSHESP) was not found within the retry window. |
| E002 | USB mount failed | The USB partition was found but could not be mounted. |
| E003 | intent unavailable | `run-intent.json` is missing, malformed, stale, or inconsistent. |
| E004 | plan unavailable | `plan.json` is missing or its hash does not match the intent. |
| E005 | catalog unavailable | The bench-list catalog is missing or its hash does not match the intent. |
| E006 | image version mismatch | The running testOS image version does not match the intent's `testos_version`. |
| E099 | runner internal error | The runner hit an internal error while executing the benchmark plan. |
| E101 | ACPI blocking | ACPI reported a boot-blocking failure. (Benign ACPI warnings do not trigger this.) |

## Private local diagnostics (boot-reliability PR)

Raw boot diagnostics are written ONLY to:

```
/run/testos/usb/PRIVATE-DIAGNOSTICS/<run_id>/
```

They are NEVER placed under `testos-results/`, the persistent evidence run
directory, or any submission bundle. Every `PRIVATE-DIAGNOSTICS/` directory
is marked with a `README.txt` containing:

```
PRIVATE — MAY CONTAIN HARDWARE IDENTIFIERS — DO NOT SUBMIT
```

What we capture (when available):

- `journalctl.txt` — `journalctl -b` with monotonic timestamps
- `dmesg.txt` — `dmesg` with monotonic timestamps
- `systemctl-failed.txt` — `systemctl --failed`
- `status-usb-mount.txt` / `status-runner.txt` — `systemctl status` for the two testOS units
- `critical-chain.txt` / `blame.txt` — `systemd-analyze` output
- `usb-discovery-timeline.txt` — the mount helper's retry timeline
- `runner-exit.txt` — runner exit status, failure category, boot attempt number
- `kernel-version.txt` / `image-version.txt` — testOS version, full image commit, kernel version

What we DO NOT capture: firmware tables, disk contents, user data,
authentication material, network credentials, or file contents unrelated
to boot diagnosis.

### Reviewing private diagnostics locally

```sh
# Read-only inspection (default safe action):
python3 tools/testos-diagnostics.py inspect /run/testos/usb/PRIVATE-DIAGNOSTICS/<run_id>

# Copy raw diagnostics to another location (prints a PRIVACY WARNING, requires --yes):
python3 tools/testos-diagnostics.py export /run/testos/usb/PRIVATE-DIAGNOSTICS/<run_id> /tmp/diag-copy --yes

# Create a sanitized copy with hardware identifiers redacted (never modifies the original):
python3 tools/testos-diagnostics.py sanitize /run/testos/usb/PRIVATE-DIAGNOSTICS/<run_id> /tmp/diag-sanitized
```

`inspect` is read-only by default. `export` requires an explicit destination
and `--yes`. `sanitize` creates a NEW reviewed copy; the sanitized output
must still pass the normal privacy scanner
(`tools/validate-testos-evidence.py`) before it may be included in any
evidence bundle.

### Privacy boundary enforcement

The strict evidence validator (`tools/validate-testos-evidence.py`) fails
closed if:

- `PRIVATE-DIAGNOSTICS` appears inside the proposed bundle (at any depth)
- any raw `dmesg.txt` / `journalctl.txt` / etc. artifact appears inside
  publishable evidence
- a symlink inside the bundle tries to reference private diagnostics (or
  anything outside the bundle — symlinks are forbidden in publishable
  evidence entirely)

Normal resume/collection leaves `PRIVATE-DIAGNOSTICS/` on the USB.

## What to photograph or transcribe if a boot failure recurs

If the HP Victus (or any other test machine) again stalls at a root prompt
or shows an ACPI error, capture:

1. **The recovery screen** — photograph the whole screen, especially the
   `Failure code:` line (E001–E101) and the `Category:` line.
2. **The boot-attempt number** — printed in the testOS banner as
   `attempt: N`.
3. **The source SHA** — printed in the banner as `source: <sha>`. Verify
   it matches `git rev-parse --short HEAD` in your repo.
4. **Any ACPI messages visible before the recovery screen** — transcribe
   the first few lines verbatim (they are not captured automatically
   unless boot reaches the runner).
5. **The USB discovery timeline** — after rebooting back to the host OS,
   run `python3 tools/testos-diagnostics.py inspect <USB>/PRIVATE-DIAGNOSTICS/<run_id>`
   and transcribe the `usb-discovery-timeline.txt` contents.

Do NOT photograph or transcribe: full dmesg dumps, MAC addresses, serial
numbers, UUIDs, hostnames, IP addresses, or the kernel command line.
Those stay in `PRIVATE-DIAGNOSTICS/` for local review only.

## Local build prerequisites

On your workstation (where you build and write the USB):

- Arch Linux (or a distro with `mkosi` available — `pacman -S mkosi` on Arch, or see `tools/env-setup.sh` for other distros)
- Rust toolchain (`pacman -S rust` or `rustup`)
- `archlinux-keyring` (for mkosi to verify packages)
- Root/sudo for `dd` and `mount`

On the test machine:

- A compatible x86-64 UEFI machine that can boot unsigned test media
- No OS prerequisites — testOS is self-contained
- At least 1GB RAM (testOS runs from RAM)
- A USB port

## Prepare and collect

Use the [guided boot and collection procedure](../docs/livedev/portable.md#boot-and-collect).
It verifies the release and adds the run identity, plan and benchmark catalog
to the USB. Flashing the raw image alone omits these steps. Preparation erases
the selected drive. Local inspection and recovery do not require a token.

## What's NOT yet built (known limitations)

- **The `--fast` kexec flag** is declared in the design but not implemented. All reboots are full cold reboots today.
- **Battery, gaming, and realtime-audio scenarios** are declared in the manifest but have no `[[benches]]` entries yet. They need hardware-specific tools (Vulkan, PipeWire, battery sysfs) and may need additional packages in `mkosi/mkosi.profiles/testos/mkosi.conf`.
- **Phoronix Test Suite integration** is not built. It would be added as a new `kind = "phoronix"` in the catalog, plus the `phoronix-test-suite` package in the mkosi profile.
- **The `testos-launcher preview` command** is implemented but only reads the bench list from the USB. A fuller version would also show free space, the testOS version, and the last run's summary.
- **Secure Boot** is not handled. The testOS UKI is unsigned. Leave Secure Boot unchanged and use a compatible test PC.
- **The Esc watcher** reads `/dev/console` directly. This works on real hardware but may not work in some VM environments. Ctrl-C is always available as a fallback.

## Design references in the repo

- `benchmarks/manifest.toml` — the 5 declared scenarios testOS aims to cover.
- `docs/testing-and-benchmarks.md` — the testing strategy doc.
- `docs/decisions/0011-benchmark-methodology.md` — the methodology ADR (status: proposed).
- `crates/rushbench/` — the existing measurement rig. testOS calls into it for `kind = "rushbench"` entries.
- `release/test-tiers.toml` — T4 (comparative benchmarks) is the release gate testOS helps unblock.
- `ROADMAP.md` — Phase D (hardware-aware optid) is the milestone this work advances.
