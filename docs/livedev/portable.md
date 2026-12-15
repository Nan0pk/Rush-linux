# Start from the repository on a fresh PC

No previous Rush installation, local run history, chat account or GitHub login
is needed. Start on the machine you want to test. Use a trusted copy of the
repository. Never run scripts supplied by a returned USB.

## Windows 10 or 11

[Run the Windows check](https://github.com/Nan0pk/Rush-linux#windows) for a local
report without Git, Python, administrator rights or a USB. You can stop there.

For the optional test plan, [download the source ZIP](https://github.com/Nan0pk/Rush-linux/archive/refs/heads/main.zip),
extract it and open `tools/livedev-windows.cmd`.
Choose 6 for a repository preview without administrator access.
For the other options see [Windows prerequisites](windows-validation.md).
The launcher downloads a fresh checkout when preparing or collecting. Use
Git for Windows and Python 3.11 or newer. A compressed image needs zstd.
The optional USB workflow needs administrator access. Leave Secure Boot and
drive encryption unchanged. Cancel any Windows offer to format a returned USB.

## Linux

With Git and Python 3.11 or newer, run this in a new working directory.

    git clone --depth 1 https://github.com/Nan0pk/Rush-linux.git && cd Rush-linux && python3 tools/livedev-portable.py

Both preview paths save the inventory, baseline dry run and pending-hardware.json
under Rush-Reports in your home directory. The last file lists unresolved
hardware gates from the repository milestones, including requirements for
other hardware classes. Baseline testing alone cannot close comparison
criteria. Hardware detection may report an ambiguous class. Review locally.

## Boot and collect

1. Use Windows option 2 to check readiness, then 3 to prepare. On Linux
   run bash tools/livedev-bootstrap.sh --auto from the checkout. Only use
   a spare USB you can erase. Check the displayed target before confirming.
   Preparation requires a verified image and both release metadata files.
   Beta.4 lacks them. Stop if release verification fails.
2. After successful preparation keep the full intent_sha256 separately
   (for example, photograph the line). Use the one-time USB boot menu on
   the target and follow the testOS console. A machine without a local OS
   needs a USB prepared on a separate compatible PC. The preparation host's
   detected hardware class may differ. Check target suitability yourself.
3. After testing, preserve the USB. On the original PC prefer Windows option
   4 or the existing --resume workflow with its independent checkpoint.
   For a different PC, get another fresh copy of the repository. Use Windows
   option 5 as administrator with exactly one testOS USB connected, or mount
   its EFI partition read-only on Linux and run the command below from the
   fresh Git checkout. Replace the sample path with the mount root.

       python3 tools/livedev-portable.py --recover /media/user/TESTOS

   Supply the saved digest at the Windows prompt or append --expect followed
   by its 64 lowercase hex characters on Linux. For multiple matching runs
   use --run-folder with one directory name under testos-results on a mounted
   partition. The tool never selects by newest timestamp.

## What recovery establishes

The portable checkpoint is the existing run-intent.json, plan.json and
bench-list.toml at the partition root. Recovery compares their bytes with
one returned run, checks hashes and runs strict validation on a private
local copy. Git may fetch missing provenance commits. Failed or incomplete
validation produces no results ZIP. Preserve the USB and retry collection
after fixing the problem. Interrupted benchmarks cannot resume mid-test.

A separately saved digest binds the intent to preparation. Without it,
recovery only establishes consistency on one USB. Neither mode authenticates
the physical machine. No local checkpoint is replaced, no collection-host
inventory is added, and no private diagnostics are copied. Passing validation
can still include failed benchmarks. Check the counts and review results.zip
under Rush-Reports in your home directory before sharing.

For an intentional contribution, inspect the extracted files and confirm the
target and original digest independently. From a Git checkout, use
python3 tools/rush-submit-evidence PATH --inspect with the extracted run
directory. Only after deciding to share, replace --inspect with
--submit-mode github to request a draft evidence PR with GitHub credentials.
Recovery itself never submits results or marks a milestone verified.
