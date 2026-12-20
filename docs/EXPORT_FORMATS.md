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

## Source archive and implementation status

The source archive `Approved Matrices.zip` has already been supplied by the project owner and is available as the source of truth. It contains 26 Excel workbooks for the approved ranks, with the original R, Q and final A matrices. The archive has already passed the independent audit (26/26 workbooks; 468/468 checks).

The distinction is that the archive has been supplied and audited, but its source matrices have not yet been ingested into the GitHub repository. The export engine must ingest these exact workbook values without modification, then re-audit the committed data before enabling downloads. Do not ask the owner to upload the archive again.
