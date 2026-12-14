# Versioning

Rush Linux uses SemVer for project releases and a Rush revision suffix for
distribution packages.

## Project Versions

Format:

```text
MAJOR.MINOR.PATCH[-PRERELEASE][+BUILD]
```

Examples:

- `0.1.0-alpha.1`
- `0.5.0-beta.1`
- `1.0.0-rc.1`
- `1.0.0`
- `0.8.0-dev+20260525.2862ac4`

## Meaning

- `MAJOR`: incompatible upgrade path, distro architecture change, policy API
  break, package format break, or unsupported migration.
- `MINOR`: new subsystem, edition, installer capability, optimizer feature,
  supported hardware class, or compatible package/update feature.
- `PATCH`: security fix, bug fix, packaging fix, benchmark harness fix, docs
  correction, or non-breaking policy improvement.

## Pre-Release Labels

- `alpha`: architecture is still moving; not installable for normal users.
- `beta`: installable test images exist; defaults can still change.
- `rc`: feature freeze; only release blockers should change.
- no suffix: stable release.

## Single Source of Truth

**`VERSION` file is authoritative for the current repository version.** References
to the current version must match it; historical versions and examples need not.

### Crate Version Policy

Rush Linux is **one product, one version**. All workspace crates (`optid`, `optctl`)
track the repository version via Cargo workspace inheritance:

```toml
# Cargo.toml (workspace)
[workspace.package]
version = "0.4.0-alpha.1"

# crates/optid/Cargo.toml
[package]
version.workspace = true
```

This ensures:
- `cargo metadata` reports a single version
- Release artifacts are coherent
- No drift between crates

### Documentation Sync

`tools/validate-versions.py` compares `VERSION` with the workspace package
version in `Cargo.toml`, the current project version in `ROADMAP.md`, and
`current_version` in `release/milestones.toml`. It also checks the README's
latest-release line and version badge when present, version literals in
`testos/install.sh`, and workspace version inheritance for `optid` and `optctl`.

Separately, `tools/validate-doc-sync.py` checks that
`docs/IMPLEMENTATION_STATUS.md` and `ROADMAP.md` contain the current version.
These checks do not establish that every version reference in the documentation
is current or that a release is ready.

## Current Version

Read `VERSION` for the current repository version. The version pointer alone
is not evidence that the corresponding release gates have passed.

## Package Versions

Package versions keep the upstream version plus a Rush revision:

```text
linux-adaptive-6.x.y-rush1
optid-0.4.0-alpha.1-rush1
systemd-<upstream>-rush1
```

Increment the Rush revision when Rush packaging, patches, build flags, policy,
or integration changes while the upstream version stays the same.

## Channels

- `unstable`: every merged development build.
- `alpha`: early milestone images and packages.
- `beta`: installable test releases.
- `rc`: release candidates.
- `stable`: supported user-facing releases after `1.0.0`.
- `security`: urgent security updates for supported stable releases.

Only `stable` and `security` are user-facing after `1.0.0`.

## Tagging Rules

- Tag names must match `v<version>`, for example `v0.4.0-alpha.1`.
- Every tag must have release notes in `RELEASES.md`.
- Every release must identify the passed test tiers.
- Never tag a version by weakening tests or documentation requirements.
