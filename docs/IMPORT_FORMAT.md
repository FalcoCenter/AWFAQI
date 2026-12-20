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
