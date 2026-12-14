# Which download do I need?

## Check a PC without installing Rush

[Download the source ZIP](https://github.com/Nan0pk/Rush-linux/archive/refs/heads/main.zip)
for the Windows launcher. Extract it and open `tools/livedev-windows.cmd`.
Press **Enter** for an offline inventory. You can leave your USB unplugged.

For Linux, use the [fresh checkout instructions](portable.md#linux). The source
ZIP contains the tools and code. It cannot boot a PC.

## Boot a test USB

**Do not flash [testOS v0.7.0-beta.4](https://github.com/Nan0pk/Rush-linux/releases/tag/v0.7.0-beta.4).**
Its original release notes describe USB preparation, but the published files
lack `testos-image-commit.txt` and `testos-version.txt`. The installers need
these to identify the image source and version. Keep verification enabled.

For a [subsequent release](https://github.com/Nan0pk/Rush-linux/releases),
check for the image, `SHA256SUMS` and both metadata files. Use
[the guided workflow](portable.md#boot-and-collect) so the installer can verify
the checksums and prepare the test plan. A bootable test image runs benchmarks
and returns results to USB. It is separate from a desktop installer.

Use an expendable USB drive. Confirmation erases its contents. Leave Secure
Boot and disk encryption unchanged. If the machine is incompatible, stick
with the inventory and planning tools.

## Already have results?

Keep the USB intact. Cancel any offer to format it. On Windows, choose
**4** on the original computer or **5** on a new one. On Linux, follow
[portable recovery](portable.md#boot-and-collect). Review the local ZIP
before sharing anything. Never post private diagnostics.
