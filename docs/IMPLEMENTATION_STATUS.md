# AWFAQI implementation status

## Added in this interface foundation
- Space-inspired responsive Arabic RTL interface.
- Library index reader and matrix-file path convention.
- Browser-side R/Q to A construction preview with preliminary checks.
- JSON and CSV download for a generated A matrix.
- Python FastAPI starter with a matching R/Q/A construction and preliminary audit endpoint.

## Data placement
- R matrices: `data/matrices/R/n{n}.json`
- Q matrices: `data/matrices/Q/n{n}.json`
- A matrices: `data/matrices/A/n{n}.json`
- Library index: existing `data/ranks.json`

Each matrix file should contain an object with a `matrix` property holding the square array, for example:
`{"order":4,"type":"R","matrix":[[1,2,3,4],...]}`

## Important limitations
- GitHub Pages serves the static HTML/CSS/JavaScript only. It does not execute Python.
- Deploy `backend/` as a separate HTTPS service before connecting the browser to the Python API.
- The current browser builder performs preliminary checks, not the complete project acceptance protocol.
- Composition research, authenticated access control, and full PNG/SVG/PDF/XLS export are not implemented by this foundation yet.
- Do not mark a candidate as approved merely because the preliminary checks pass.
