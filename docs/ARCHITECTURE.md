# AWFAQI Core Architecture

## Purpose

AWFAQI separates trusted reference data from experimental construction. A generated or imported candidate is never considered approved merely because it was produced successfully.

## Core components

1. **Source Data Store** — immutable imported R/Q/A matrices, source workbook identity, file hash, order, and ingestion metadata.
2. **Construction Engine** — derives A only through A = n × (R − 1) + Q. It does not grant approval.
3. **R/Q Research Engine** — searches, enumerates, or composes candidate R and Q matrices under explicit constraints. Every run records its method, parameters, seed (if applicable), and parent matrices.
4. **Audit Engine** — independently validates the candidate against the complete AWFAQI rule set and produces a machine-readable report.
5. **Approval Registry** — accepts only a candidate whose source data is stored, its audit report passes every required check, and its provenance is recorded.
6. **Public Library & Exporters** — expose approved records only. Experimental candidates and failed audits remain outside the approved library.

## Candidate lifecycle

`draft → generated/imported → structurally_valid → audited_pass | audited_fail → pending_approval → approved`

A candidate may also be rejected or archived. Re-running an audit creates a new immutable audit record; it must not overwrite historical results.

## Required invariants

- Never mutate imported source matrices during normalization, rendering, or export.
- Rebuild A from R and Q and compare it with any supplied A.
- Keep independent archive-audit status distinct from repository-ingested and repository-approved status.
- Approval is a separate action after a complete passing audit.
- Every candidate and audit report has a stable ID and source/provenance metadata.
- The library API returns approved records only; experimental records require an explicit research view.

## Proposed repository layout

- `src/awfaqi/audit.py` — existing mathematical audit.
- `src/awfaqi/build.py` — A construction.
- `src/awfaqi/ingest.py` — workbook and structured-data ingestion (planned).
- `src/awfaqi/candidates.py` — candidate lifecycle and provenance (planned).
- `src/awfaqi/search/` — R/Q search strategies and composition (planned).
- `src/awfaqi/approval.py` — approval policy enforcement (planned).
- `src/awfaqi/export/` — PNG, CSV, XLS, and PDF exporters (planned).
- `data/source/` — immutable source matrices (planned).
- `data/audits/` — machine-readable audit reports.
- `data/registry/` — approved-library registry (planned).
- `schemas/` — versioned data contracts.

## Implementation order

1. Preserve and ingest the 26 source workbooks without changing values.
2. Re-audit the ingested repository data.
3. Implement candidate/provenance records and approval gate.
4. Implement bounded R/Q search and composition experiments.
5. Add the research and audit interfaces.
6. Enable library display and exports only from approved stored matrices.
