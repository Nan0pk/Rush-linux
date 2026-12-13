#!/usr/bin/env python3
"""
Validate evidence integrity (Dragnet gate).

Enforces the project's Evidence Rule mechanically: a milestone exit criterion
may be marked `verified = true` in release/milestones.toml ONLY when it carries
a `transcript = "<path>"` that points to a committed, non-empty file under
release/evidence/. Completed milestones require one verified record per exit
criterion, except the first two alphas without criterion records.

Also scans release/milestones.toml and release/evidence/**/*.md for any
`release/evidence/...` path mention that does not resolve on disk (closes the
blind spot left by the markdown-link checker, which does not inspect paths
inside code blocks, tables, or TOML strings).

evidence-validator phase (Prompt 5): also calls tools/validate-hwtest-evidence.py
for every hardware evidence bundle (any directory under release/evidence/host-bench/
that contains a hwtest-manifest.json file). The hardware validator performs
content-aware validation (manifest parses, source version/commit exist, hardware
slot valid, laptop battery present, battery/AC runs match power source, baseline/
optid paired, sample count sufficient, results parse, privacy report exists,
secrets absent, AI not evidence, event chain intact).

Exit non-zero on any violation. This is a required CI status check; it runs on
every push and PR with no path filter and cannot be skipped by editing a doc.
"""

import re
import subprocess
import sys
from pathlib import Path
import tomllib

MILESTONES = Path("release/milestones.toml")
EVIDENCE_DIR = Path("release/evidence")
HOST_BENCH_DIR = EVIDENCE_DIR / "host-bench"
HWTEST_VALIDATOR = Path("tools/validate-hwtest-evidence.py")
ROOT = Path(__file__).resolve().parent.parent

# Matches a repo-relative evidence path mention in free text / TOML / markdown.
PATH_RE = re.compile(r"release/evidence/[A-Za-z0-9._/\-]+")


def load_milestones() -> dict:
    if not MILESTONES.exists():
        print(f"ERROR: {MILESTONES} not found")
        sys.exit(1)
    with MILESTONES.open("rb") as f:
        return tomllib.load(f)


# These two releases predate criterion records. Never exempt supplied records.
LEGACY_VERSIONS = {"0.1.0-alpha.1", "0.2.0-alpha.1"}


def check_verified_have_transcripts(data: dict) -> list[str]:
    """Require full coverage on completion and validate every supplied transcript."""
    errors: list[str] = []
    # Check the Git index so new evidence can be staged and checked before committing.
    files = subprocess.run(
        ["git", "ls-files", "-z", "--", str(EVIDENCE_DIR)], capture_output=True, text=True
    )
    if files.returncode:
        return ["Cannot check tracked evidence files. Run from the repository root."]
    tracked = set(files.stdout.split("\0"))
    for ms in data.get("milestone", []):
        ver = ms.get("version", "<unknown>")
        rows = ms.get("criteria_status", [])
        goals = ms.get("exit_criteria", [])
        complete = ms.get("status") == "complete"
        if complete and ver in LEGACY_VERSIONS and "criteria_status" not in ms:
            continue
        if not isinstance(goals, list) or not all(isinstance(g, str) and g.strip() for g in goals):
            errors.append(f"{ver}: invalid exit criteria")
            continue
        if len(set(goals)) != len(goals) or (complete and not goals):
            errors.append(f"{ver}: completed milestones need distinct, nonempty exit criteria")
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            errors.append(f"{ver}: expected an array of verification records")
            continue
        seen = set()
        for c in rows:
            crit = c.get("criterion")
            label = f"{ver}: criterion {crit!r}"
            if crit not in goals or crit in seen:
                errors.append(f"{label} is unknown or duplicated")
                continue
            seen.add(crit)
            verified = c.get("verified", False)
            transcript = c.get("transcript", "")
            if not isinstance(verified, bool) or (complete and not verified):
                errors.append(f"{label} requires a boolean verification, true for completion")
            if transcript == "" and not verified:
                continue
            if not isinstance(transcript, str) or not transcript:
                errors.append(f"{label} needs a transcript path")
                continue
            path = Path(transcript)
            if (
                transcript not in tracked
                or EVIDENCE_DIR not in path.parents
                or ".." in path.parts
                or any(p.is_symlink() for p in (path, *path.parents))
                or not path.is_file()
                or not path.stat().st_size
            ):
                errors.append(
                    f"{label} transcript {transcript!r} must be a tracked, nonempty regular "
                    f"file under {EVIDENCE_DIR}/ without symlinks"
                )
        if complete:
            for missing in sorted(set(goals) - seen):
                errors.append(f"{ver}: missing verification record for {missing!r}")
    return errors


def check_path_mentions_resolve() -> list[str]:
    """Scan milestones.toml + evidence markdown for evidence-path mentions that
    do not resolve. Catches dangling citations (e.g. a referenced transcript
    file that was never committed)."""
    errors: list[str] = []
    files: list[Path] = []
    if MILESTONES.exists():
        files.append(MILESTONES)
    if EVIDENCE_DIR.exists():
        # Skip auto-generated Dragnet run reports: they embed validator output
        # verbatim (which may quote transient/historical paths) and are
        # observational snapshots, not curated evidence citations.
        files.extend(
            p for p in sorted(EVIDENCE_DIR.rglob("*.md"))
            if not p.name.startswith("DRAGNET-")
        )

    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        for m in PATH_RE.findall(text):
            mention = m.rstrip(".,;:)]}>\"'`")
            # A bare directory prefix that is clearly a glob/example is skipped.
            if mention.endswith("/"):
                continue
            if not Path(mention).exists():
                errors.append(f"{f}: references {mention!r} which does not exist")
    return errors


def check_hwtest_evidence_bundles() -> list[str]:
    """evidence-validator phase: call tools/validate-hwtest-evidence.py for every
    hardware evidence bundle under release/evidence/host-bench/ that contains a
    hwtest-manifest.json file. Returns a list of error strings (empty if no
    bundles or all pass).

    Skips the _TEMPLATE/ directory (it's a shape template, not evidence).
    """
    errors: list[str] = []
    if not HOST_BENCH_DIR.exists():
        return errors

    # Find every directory containing hwtest-manifest.json, excluding _TEMPLATE.
    bundles = []
    for p in HOST_BENCH_DIR.rglob("hwtest-manifest.json"):
        if "_TEMPLATE" in p.parts:
            continue
        bundles.append(p.parent)

    if not bundles:
        return errors

    for bundle in sorted(bundles):
        rel = bundle.relative_to(ROOT)
        try:
            r = subprocess.run(
                ["python3", str(HWTEST_VALIDATOR), "--bundle", str(bundle)],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(ROOT),
            )
            if r.returncode != 0:
                # Collect the validator's error lines.
                for line in r.stdout.splitlines() + r.stderr.splitlines():
                    if line.strip().startswith("error:"):
                        errors.append(f"{rel}: {line.strip()}")
                if not any("error:" in line for line in r.stdout.splitlines() + r.stderr.splitlines()):
                    errors.append(f"{rel}: hardware evidence validation failed (see validator output)")
        except (OSError, subprocess.TimeoutExpired) as e:
            errors.append(f"{rel}: could not run hardware validator: {e}")

    return errors


def check_transcript_reuse(data: dict) -> list[str]:
    """Warn (not fail) when two distinct transcript files are byte-identical.

    A single boot session legitimately verifies several criteria at once
    (e.g. v0.3 c1–c4 all happen in one multi-user.target boot), so the
    *same* transcript file is sometimes committed under multiple paths.
    Reuse is therefore allowed, but it must be acknowledged in at least
    one of the citing criteria's `note` fields so a reader is not
    surprised by byte-identical transcripts under different names.

    This function returns a list of *warnings* (not errors). The caller
    decides whether to print them as warnings or escalate to errors.
    """
    import hashlib

    warnings: list[str] = []
    # path -> (version, criterion)
    path_to_meta: dict[str, tuple[str, str]] = {}
    # path -> note text (if any)
    note_for_path: dict[str, str] = {}
    for ms in data.get("milestone", []):
        ver = ms.get("version", "<unknown>")
        for c in ms.get("criteria_status", []):
            crit = c.get("criterion", "<unnamed>")
            transcript = c.get("transcript")
            if not transcript:
                continue
            path_to_meta[transcript] = (ver, crit)
            if transcript not in note_for_path:
                note_for_path[transcript] = c.get("note", "")

    # Hash every transcript file on disk; group paths by content hash.
    by_hash: dict[str, list[str]] = {}
    for path in path_to_meta:
        p = Path(path)
        if not p.is_file():
            continue  # missing-file is already caught by the strict checks
        h = hashlib.md5(p.read_bytes()).hexdigest()
        by_hash.setdefault(h, []).append(path)

    for h, paths in by_hash.items():
        if len(paths) < 2:
            continue
        # Is the reuse acknowledged in *any* of the citing criteria's notes?
        acknowledged = False
        for path in paths:
            note = note_for_path.get(path, "")
            low = note.lower()
            if any(k in low for k in (
                "same transcript", "shared", "single boot",
                "same boot session", "same boot", "byte-identical",
            )):
                acknowledged = True
                break
        labels = []
        for path in paths:
            ver, crit = path_to_meta[path]
            labels.append(f"{ver}/{crit}")
        locs = ", ".join(labels)
        flag = "" if acknowledged else " (UNACKNOWLEDGED — add a note or this is drift)"
        warnings.append(
            f"byte-identical transcript (md5 {h[:8]}) cited by {len(paths)} "
            f"criteria: {locs}{flag}"
        )
    return warnings


def main() -> None:
    print("=" * 60)
    print("Rush Linux \u2014 Evidence Integrity Check (Dragnet gate)")
    print("=" * 60)

    data = load_milestones()
    errors = check_verified_have_transcripts(data)
    errors += check_path_mentions_resolve()

    # Transcript-reuse check: warn, do not fail. Reuse is legitimate when
    # a single boot verifies several criteria; the warning flags *unacknowledged*
    # reuse so a future contributor either adds a note or splits the transcript.
    reuse_warnings = [] if errors else check_transcript_reuse(data)
    if reuse_warnings:
        print("\n\u2500\u2500 Check: transcript reuse (advisory) \u2500\u2500")
        for w in reuse_warnings:
            print(f"  \u26a0  {w}")

    # evidence-validator phase: also validate hardware evidence bundles.
    hw_errors = check_hwtest_evidence_bundles()
    if hw_errors:
        print("\n── Check: Hardware evidence bundles (content-aware) ──")
        for e in hw_errors:
            print(f"  ✗ {e}")
    errors.extend(hw_errors)

    # De-duplicate while preserving order.
    seen = set()
    unique = [e for e in errors if not (e in seen or seen.add(e))]

    print("\n" + "-" * 60)
    if unique:
        print(f"FAILED: {len(unique)} evidence-integrity violation(s)")
        for e in unique:
            print(f"  ✗ {e}")
        print("-" * 60)
        print(
            "\nEvery `verified = true` criterion must cite a committed transcript "
            "via `transcript = \"<path>\"`. Produce the transcript, or set the "
            "criterion back to `verified = false` until it exists."
        )
        sys.exit(1)
    else:
        print("PASSED: all verified criteria carry resolving transcripts; "
              "no dangling evidence citations")
        print("-" * 60)
        sys.exit(0)


if __name__ == "__main__":
    main()
