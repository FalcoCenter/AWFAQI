# Export formats

Every approved rank will expose the following exports from its stored source matrices (R, Q and A):

- **PNG — monochrome:** high-resolution black-on-white output.
- **PNG — rank colors:** each rank (the group of n consecutive values) receives its own distinct, repeatable color. The legend and numbers remain readable.
- **CSV:** the selected matrix as comma-separated values, UTF-8.
- **XLS:** an Excel-compatible workbook containing the selected matrix and its metadata. The exporter must produce a genuine legacy .xls file when that format is selected (not merely rename an .xlsx file).
- **PDF:** print-ready output with page orientation and page dimensions selected from the matrix order.

## Image sizing

PNG dimensions must be calculated from the matrix order, not fixed to one canvas size. Cell dimensions, margins, grid lines, and font size scale with n. For large ranks, the renderer must preserve legible digits and avoid clipping; the export UI should offer a high-resolution setting and report the resulting pixel dimensions before download.

## Export source and integrity

Exports must be generated from the repository's stored R, Q and A data, never from reconstructed or placeholder values. Before export, verify that A = n × (R − 1) + Q and that the selected matrix exists for the requested rank. Keep the original matrix values unchanged in every format.

## Current implementation status

This specification is accepted. The repository currently contains archive-audit reports and rank metadata, but the original R, Q and A matrix arrays have not yet been ingested into the repository. Therefore actual matrix exports cannot be enabled honestly until source-matrix ingestion is complete and the committed data is re-audited.
