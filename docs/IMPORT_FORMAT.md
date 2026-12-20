# Source Excel ingestion

AWFAQI imports source workbooks as candidates; import is not approval.

## Workbook layout

The importer expects three worksheets named `R{n}`, `Q{n}`, and `A{n}`
(for example, `R20`, `Q20`, `A20`). Plain `R`, `Q`, and `A` names
are also accepted. A custom mapping can be supplied for other sheet names.

Each worksheet must contain one contiguous `n × n` integer block near its
top-left corner. A title row above the matrix is supported. The importer reads
the displayed/cached cell values and does not recalculate or rewrite the source
workbook.

## Python API

```python
from awfaqi import load_excel_candidate

candidate, report = load_excel_candidate(
    "source.xlsx",
    order=20,
)

print(candidate.source_sha256)
print(candidate.status)
print(report.checks)
```

Install the Excel extra with `pip install awfaqi[excel]`.

## Provenance and approval

The candidate records the original workbook filename and SHA-256 digest.
The R, Q, and A values are passed to the independent 18-check audit. A failed
or malformed workbook remains a failed candidate; no source values are repaired
or silently substituted. Approval remains a separate operation and requires
all 18 checks, unchanged content since the audit, and repository source
ingestion.

For workbooks whose sheet names differ:

```python
candidate, report = load_excel_candidate(
    "source.xlsx",
    order=20,
    sheet_names={
        "R": "Rank Matrix",
        "Q": "Position Matrix",
        "A": "Final Square",
    },
)
```


## Import the complete approved archive

The repository now includes `data/source_workbooks.json`, which records each
workbook's SHA-256, exact R/Q/A worksheet names, and 1-based matrix origin.
This matters because the source archive uses more than one naming convention
for the final matrix (including `A{n}`, `A{n}_Final`, and `N{n}`) and some
large worksheets omit their declared dimensions.

Run the batch importer from the repository root:

```bash
python tools/import_archive.py "/path/to/Approved Matrices.zip"
```

The importer verifies the archive hash and each workbook hash, imports the
three matrices at their recorded coordinates, and recomputes all 18 checks.
It stages all 26 JSON payloads and publishes them only after every workbook
passes. Output files are written to `data/matrices/n{n}.json`.

A passing import is still distinct from repository approval. Review and commit
the generated source payloads, then create explicit approval records through
the approval gate.
