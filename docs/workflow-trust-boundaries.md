# Workflow trust boundaries

The capability-sealing kernel-proof workflow runs its test-only binary and
supervisor on a GitHub-hosted Linux runner. Its checkout is read-only and does
not persist credentials; third-party actions are pinned to full commit
references. The proof and uploaded log remain scoped to that runner and exact
checked-out commit. The non-75 exit proof must fail explicitly if its journal
contains a scheduled restart: `tools/test-capability-proof-workflow.py` runs the
workflow's guard against positive, negative and unreadable journal fixtures.
A journal inspection error also fails the proof. Proof runs
before this fix used a standalone negated grep under Bash errexit, which could
continue to write a pass marker even when the grep found a restart; inspect the
other recorded restart count and logs before relying on that earlier evidence.
These runs do not establish a physical-hardware result or change any optid
package status.

Release Drafter runs only on pushes to main and uses a pinned action with the
existing write permission needed to update a draft release, and read access to
pull requests. It does not run on pull requests. A main push can update a draft
release; this side effect must be resolved with the owner before integration
under the proposal-only release restriction. This automation is not an
authorization to publish a release or create a version tag. An action
pin limits tag-movement risk, but does not establish the action is free of
vulnerabilities. Review changes and their CI results before integration.
