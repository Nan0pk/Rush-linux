# Contributing to Rush Linux

## First contribution

- **Test a PC.** [Preview hardware and pending tests](docs/livedev/portable.md)
  without writing a USB. [Check image readiness](docs/livedev/downloads.md)
  before attempting a physical run.
- **Report a problem.** [Choose an issue template](https://github.com/Nan0pk/Rush-linux/issues/new/choose)
  and include the failing step, platform and version. Redact identifiers and
  credentials. Use the [security policy](SECURITY.md) for vulnerabilities.
- **Change code or documentation.** Check [current work](docs/plans/current-work.md)
  and open pull requests before starting. If you edit front-page commands,
  update [the manifest](docs/frontpage/project.toml) and regenerate the README
  with `python3 tools/render-frontpage.py --write`.

## Ways to Contribute

You don't have to write Rust to help. Here are all the ways you can contribute:

| Area | Examples |
|------|----------|
| **Code** | Fix bugs in `optid`/`optctl`, add sensors, improve policy engine |
| **Documentation** | Fix typos, write tutorials, improve architecture docs |
| **Testing** | Write tests, run benchmarks, test on real hardware |
| **Kernel config** | Tune config fragments, test on specific hardware |
| **Packaging** | Write new recipes, improve the build system |
| **Design review** | Comment on proposed ADRs, review architectural direction |
| **Bug reports** | File detailed issues with logs and reproduction steps |
| **Community** | Help others in Discussions, mentor new contributors |

Every one of these is a real contribution. We celebrate all of them.

---

## Quick Start

### 1. Get the code

```sh
git clone https://github.com/Nan0pk/Rush-linux.git
cd Rush-linux
```

### 2. Start a work session

```sh
bash tools/start-work.sh "fix typo in adaptive-engine.md"
```

This validates the starting state and creates a work branch when needed.

### 3. Build

You need a current Rust toolchain and a Linux environment (native or container).

```sh
cargo build --workspace
cargo test --workspace
```

### 4. Make a change

See **[Your First Contribution](docs/contributing/first-pr.md)** for a
step-by-step walkthrough.

### 5. Validate and finish

```sh
bash tools/finish-work.sh --dry-run
```

This runs the same change-aware checks selected by CI without committing or
pushing. When they pass, publish deliberately with:

```sh
bash tools/finish-work.sh "docs: fix typo in adaptive-engine"
```

If you need to leave mid-work, edit `DIRTY_STATE.md` to describe what's
done and what's left. The next contributor will see it.

---

## Your First Contribution

Looking for something to work on? Check issues labeled
[`good first issue`](https://github.com/Nan0pk/Rush-linux/labels/good%20first%20issue).
These are specifically chosen to be approachable for newcomers.

For a full walkthrough, see **[docs/contributing/first-pr.md](docs/contributing/first-pr.md)**.

**Stuck?** Open a [Discussion](https://github.com/Nan0pk/Rush-linux/discussions)
or comment on the issue — we're happy to help.

---

## Understanding the Project

Before making significant changes, read these to understand the architecture:

**Essential (read first):**
- [docs/SPEC-northstar.md](docs/SPEC-northstar.md) — product intent and invariants
- [docs/architecture.md](docs/architecture.md) — the four-layer system design

**For your area:**
- [docs/adaptive-engine.md](docs/adaptive-engine.md) — how `optid` works
- [docs/kernel-policy.md](docs/kernel-policy.md) — kernel config decisions
- [docs/packaging-and-builds.md](docs/packaging-and-builds.md) — build system
- [docs/decisions/](docs/decisions/) — Architecture Decision Records (ADRs)

**For context:**
- [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md) — what's done and what's next
- [ROADMAP.md](ROADMAP.md) — the path to v1.0

---

## Pull Request Process

1. **Fork and branch.** Create a feature branch from `main`.
2. **Make focused changes.** One logical change per PR. Keep it scoped.
3. **Update documentation.** If your change affects behavior, defaults, policy,
   boot flow, kernel config, recipes, or services — update the relevant docs
   in the same PR. See [docs/documentation-policy.md](docs/documentation-policy.md).
4. **Run relevant checks.** `bash tools/finish-work.sh --dry-run` selects the
   same checks as the pull-request gate.
5. **Open the PR.** Fill out the PR template completely.
6. **Respond to review.** We aim for initial review within 7 days.

### Documentation Is Required

Docs are part of acceptance criteria. Changes to behavior, defaults, policy,
boot/update flow, kernel fragments, recipes, or tests **must** update the
relevant docs in the same change. The active documentation map
(`docs/docmap.toml`) identifies maintained docs and the code they describe;
research and decisions have their own indexes. See
[documentation-policy.md](docs/documentation-policy.md) for the full list of
what must be documented per change type.

### Review Criteria

We look for:

- Tests pass, clippy is clean, formatting is correct.
- Documentation is updated in the same PR.
- The change aligns with the project's modern-defaults direction.
- No guardrails are weakened without justification.
- Privileged actions have explainable reasons and are allowlisted.

---

## Design Rules

These are the project's architectural guardrails. Changes that violate them
will need a compelling justification:

- **One policy owner.** `optid` owns runtime optimization. Don't add competing
  daemons (TLP, power-profiles-daemon, TuneD) as active defaults.
- **Modern defaults only.** No X11, PulseAudio, iptables, cgroup v1, or SysV
  init as defaults. Wayland, PipeWire, nftables, cgroup v2, UKI.
- **Explainable behavior.** Every `optid` action must have a reason visible
  through `optctl explain`.
- **No undocumented changes.** Behavior changes without matching docs are
  incomplete, even if tests pass.
- **Deterministic before ML.** Prefer explicit policy over heuristic or ML
  tuning until deterministic policy has benchmarks and rollback.
- **No weakened guardrails.** Don't loosen safety constraints to make a
  benchmark look better.

---

## Communication

| Channel | Purpose |
|---------|---------|
| [GitHub Issues](https://github.com/Nan0pk/Rush-linux/issues) | Bug reports, feature requests, tracked work |
| [GitHub Discussions](https://github.com/Nan0pk/Rush-linux/discussions) | Questions, ideas, show & tell, announcements |
| [Security Advisories](https://github.com/Nan0pk/Rush-linux/security/advisories/new) | Private vulnerability reports |

## Code of Conduct

This project follows the [Contributor Covenant v2.1](CODE_OF_CONDUCT.md).
Please be respectful and inclusive in all interactions.

## Recognition

Contributors are acknowledged in the [AUTHORS](AUTHORS) file and in release
notes. We value all contributions — code, docs, testing, design, and community.

---

## Get Help

If you're ever unsure about anything:

- **Ask in [Discussions](https://github.com/Nan0pk/Rush-linux/discussions)**
  — no question is too basic.
- **Comment on the issue** you want to work on — we can scope it together.
- **Open a draft PR** early — we'll give feedback before you polish.

We'd rather help you succeed than have you struggle alone. Welcome aboard.

---

## Agent Work Protocol

Agents build and test their own work, then open a draft pull request. A cold,
independent verifier is required for hardware, security, boot, performance,
milestone, and release claims—not for every typo or ordinary unit-tested bug.
An authorized coordinating agent may merge to `main` after independent review
and required checks, following [the agent protocol](docs/agent-protocol.md).

See [AGENTS.md](AGENTS.md), the [project workflow](docs/project-workflow.md), and
the [evidence protocol](docs/agent-protocol.md) for the complete rules.

## The Builder/Verifier Protocol & Evidence Rule

To prevent false certifications and untested code from entering `main`, Rush Linux enforces a strict **Builder/Verifier Protocol**:

1. **Builder Role**: A contributor or AI Agent executing a Work Package (WP) creates a branch, pushes commits, and opens a PR. A Builder **may claim completion but may never certify it**.
2. **Verifier Role**: A separate contributor or AI Agent must check out the PR branch cold, run the WP's acceptance criteria verbatim, and log the results into a `VERIFICATION.md` template attached to the PR.
3. **The Evidence Rule (Non-negotiable)**: An exit-criterion checkmark may only be granted if accompanied by an **embedded command transcript**: the literal command executed, its literal output (or attached log), the date, and the host description. A syntax check (`bash -n`) or compilation check is not proof of end-to-end execution.
