# Getting started with Rush Linux

Rush Linux is an Arch-based operating system in early beta. Its power manager,
`optid`, uses workload, temperature and power readings to decide when to favor
responsiveness or save energy. You can inspect proposed changes in dry-run mode.

## Choose your first step

| Goal | Guide |
| --- | --- |
| Check a Windows PC without administrator access | [Windows inventory](livedev/windows-validation.md) |
| Preview tests on Linux | [Fresh checkout](livedev/portable.md#linux) |
| Get the right download | [Source ZIP and test images](livedev/downloads.md) |
| Collect results on another machine | [USB recovery](livedev/portable.md#boot-and-collect) |
| Understand hardware controls | [How the adaptive engine works](adaptive-engine.md) |
| Build from source | [Build system](build-system.md) |

**USB warning.** The v0.7.0-beta.4 test image lacks two required verification
files. Use a local preview and keep your firmware settings unchanged.

![Workload and power readings feed a policy decision. Dry runs log it. Explicit apply mode checks limits before writing.](assets/control-loop.svg)

## Help with testing

[Hardware support](hardware-support.md) describes the target platforms.
Read the [benchmark methodology](testing-and-benchmarks.md) before interpreting
results. A local inventory cannot establish performance or battery improvements.

[Repository](https://github.com/Nan0pk/Rush-linux) ·
[Ask a question](https://github.com/Nan0pk/Rush-linux/discussions) ·
[Report a problem](https://github.com/Nan0pk/Rush-linux/issues/new/choose)
