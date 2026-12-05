# PR Gate trust boundary

PR Gate runs on pull requests targeting main, pushes to main, and manual
requests. Its path classifier selects test lanes, and edits to the gate
workflow itself run every lane. A skipped lane is not a passing execution.

The gate only needs repository read access: checkout does not persist the
credential, and referenced actions are pinned to full commit IDs. The stable
Rust toolchain is explicitly selected even when its installer action is pinned.
These pins do not audit the pinned action code or lock the Rust toolchain to a
fixed compiler version. Inspect current CI and independently review changes to
the gate before integration; never make its lane selector or aggregate result
pass by bypassing a failing check.
