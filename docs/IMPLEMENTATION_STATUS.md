# AWFAQI implementation status

## Implemented in the current static interface
- Responsive Arabic RTL interface with a space-inspired visual theme.
- Search-first library: no matrix cards or matrix files are loaded until the visitor enters an order and searches.
- After a search, the visitor can request the matching R, Q, or A file using the repository path convention.
- Browser-side R/Q to A construction preview with preliminary checks.
- JSON and CSV export for a generated result.
- PNG export with black-and-white or rank-based colors.
- XLSX export with R, Q, and A worksheets; rank-based cell fills are applied when color mode is selected.
- Interface sections for testing, composition research, access governance, and documentation.
- Python FastAPI starter with a matching R/Q/A construction and preliminary audit endpoint.

## Data placement
- R matrices: `data/matrices/R/n{n}.json`
- Q matrices: `data/matrices/Q/n{n}.json`
- A matrices: `data/matrices/A/n{n}.json`
- Library index: existing `data/ranks.json`

Each matrix file should contain an object with a `matrix` property holding the square array, for example:
`{"order":4,"type":"R","matrix":[[1,2,3,4],...]}`

## Not yet implemented / limitations
- The approved matrix JSON payloads have intentionally not been uploaded yet. The library can find an indexed order, but its matrix file will report unavailable until the matching JSON is added.
- GitHub Pages serves static HTML/CSS/JavaScript only. It does not execute Python.
- Deploy `backend/` as a separate HTTPS service before connecting the browser to the Python API.
- The current browser builder and Python starter perform preliminary checks, not the complete project acceptance protocol.
- Composition research is currently an interface section, not a working composition solver or persistent experiment database.
- Access governance is currently an explanatory interface section. There are no real user accounts, one-time access codes, approvals, or server-enforced permissions yet.
- SVG and PDF export are not implemented in this pass. XLSX is provided; legacy binary XLS is not.
- Do not mark a candidate as approved merely because the preliminary checks pass.
