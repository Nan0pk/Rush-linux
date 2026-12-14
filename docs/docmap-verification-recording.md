# Recording documentation verification

`docs/docmap.toml` records when each mapped document was checked against the
repository's actual implementation and dependencies. Editing a document or
changing a dependency does not, by itself, establish that the document was
verified. Read the document and compare its claims and commands to the relevant
code, policy, evidence and dependencies first; correct discrepancies or leave
the date unchanged. Review every dependent document separately rather than
inheriting the date.

Only after that review, record the paths actually checked:

```sh
python3 tools/update-docmap-dates.py --verified path/to/document.md
```

Repeat `--verified` for each independently checked path. With no path, an
unknown path, a missing file, or an ambiguous date section, the tool fails
without writing. It edits only the named sections, even if multiple entries
share a date. The flag is an attestation by the caller, not automatic proof of
review. It must not be used to make stale documentation appear current.
