# Testing from Windows

To [preview a test plan](portable.md#windows-10-or-11), use Git for Windows and
Python 3.11+. The planner saves the plan and hardware details locally. It cannot
certify Linux drivers or performance.

## Optional Windows menu

Open `tools/livedev-windows.cmd` from a trusted checkout. The numbers are menu
choices, not steps. Press Enter or Q to quit. The former inventory shortcut
(1) also exits. The launcher runs Windows PowerShell with a process-only
execution policy. Respect managed PC restrictions.

**Do not prepare a USB with [beta.4](downloads.md)**.

2. **Check readiness** queries public GitHub release metadata. For complete
   checks run the launcher as Administrator. Use a compatible x86-64 UEFI
   test machine, Git for Windows, Python 3.11+ and zstd for compressed images.
   Leave Secure Boot and BitLocker unchanged. The unsigned image is unsuitable
   for Secure Boot. If encryption is active or status is unknown, stop here.
   A release missing SHA256SUMS, testos-image-commit.txt or testos-version.txt
   requires maintainer repair. Never skip verification.
3. **Prepare** only with backups and exactly one expendable USB connected.
   Disconnect other external drives. Administrator access and internet are
   required. Preparation downloads current main from Nan0pk/Rush-linux and
   the testOS image. Confirm the displayed disk number, model and size.
   Typing yes erases the entire selected USB. Cancel if unsure. Leave it
   connected until readback succeeds. Use the one-time boot menu, select the
   USB and follow testOS prompts. Keep the usual Windows boot order.
4. **Results** runs as Administrator on the same Windows account after returning
   to Windows. Cancel any Windows request to format the USB. Reconnect it and
   choose 4. This downloads current validation tools and may fetch commits.
   It checks the saved checkpoint, nonce, plan and strict evidence rules before
   printing the local ZIP path. Review contents privately before sharing.
   No GitHub submission is requested. Preserve the USB on failure.

5. **Recover on a fresh PC** uses one trusted testOS USB and a new checkout.
   No previous host profile is needed. See [portable testing](portable.md).
   Use option 4 when the original checkpoint is available.

6. **Preview** uses Git and Python 3.11+ to list unresolved hardware tests
   alongside a local inventory and baseline plan. No elevation is needed.

Options 3 through 6 use fresh checkouts under %LOCALAPPDATA%\Rush\kit-*.
After successful collection these checkout folders can be removed. Keep the
livedev-runs folder containing the checkpoint data and results.
