# AWFAQI

A research and validation project for constructing, auditing, and exploring approved magic-square matrices using the R/Q/A model.

## Scope
- Store approved source matrices R and Q and their derived matrix A.
- Rebuild A using `A = n * (R - 1) + Q`.
- Validate permutations, magic constants, rank constraints, and row/column/diagonal rules.
- Export validated matrices to common formats.

Approval status is subject to verification against the source files and audit results.


## Source archive audit

The 26 workbooks in `Approved Matrices.zip` were independently checked against the R/Q/A rules. Per-order reports are in `data/audits/`; source archive checksum and aggregate results are in `data/source_archive.json`. Original XLSX binaries remain in the supplied archive and have not yet been copied into this repository.

Re-run the audit locally with `pip install -e ".[excel]"` and `python tools/audit_archive.py "Approved Matrices.zip"`.
