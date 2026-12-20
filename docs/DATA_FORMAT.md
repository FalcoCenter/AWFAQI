# Initial data format

Each order will have a directory such as `data/approved/n6/` containing:

- `R.csv`: source rank matrix.
- `Q.csv`: source position matrix.
- `A.csv`: final matrix, reproducible from R and Q.
- `metadata.json`: order, constants, source filename, audit version and status.
- `audit.json`: machine-readable audit results.

Original source files must be preserved unchanged. Derived files must be reproducible
and must never overwrite source evidence.
