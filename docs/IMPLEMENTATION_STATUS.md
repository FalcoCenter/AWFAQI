# AWFAQI implementation status

Updated: 2026-12-24

## Implemented in the repository

### Mathematical engine
- Server-side construction of the final magic square: `A = n * (R - 1) + Q`.
- Full audit checks: square dimensions and integer values; R row/column/main-diagonal/anti-diagonal permutations; Q range and required line sums; Q uses positions 1..n exactly once inside every rank; A contains 1..n² exactly once; A row/column/both diagonal magic sums; no repeated rank in any A row, column, or main diagonal.
- Block composition for two already audited (R,Q) pairs. The generated pair is audited again; failed components are rejected and a failed composite is never labelled successful.
- Supported engine order limit: 2..1000 (resource limits should be configured before public production use).

### Experiments and approval
- SQLite-backed experiment persistence with per-user ownership and admin/owner review access.
- Owner-only final approval/rejection endpoint. A candidate cannot be approved unless its stored full-audit result passed.
- Approval status and approval actor/time are stored separately from the audit result.

### Accounts and secure file access
- One-time owner bootstrap using private hosting environment variables; bootstrap closes after the first owner is created.
- Password hashing with PBKDF2-HMAC-SHA256 and expiring signed API tokens.
- Owner-created user accounts with user/admin roles.
- Owner-controlled granular admin permissions: view users, view access requests, decide access requests, and view audit log.
- File access requests are scoped to one order, one file type (R/Q/A), and one action (view/download).
- Approvals issue a one-time secret code stored only as a hash. Redeeming the code consumes it and issues a short-lived, file-scoped token. Active grants can be revoked server-side.
- Audit log for important account, access, experiment, and mathematical operations.
- CORS is restricted to the GitHub Pages origin by default; PUT is enabled for owner permission updates.

### Website integration
- Python API URL field, health check, login/logout and one-time owner bootstrap controls.
- Builder sends R/Q to the API when signed in; full audit response is rendered in the UI.
- Composition workbench calls the server composition endpoint.
- Build and composition experiments can be saved; the owner can request final approval after reviewing the audit report.
- User creation, administrator permission editing, and access-request review controls.
- SVG and PDF exports for the displayed matrix; PNG/XLSX remain available.
- The library still loads matrix payloads only after the visitor searches and opens a result.

### Deployment preparation
- Dockerfile and Render Blueprint are included.
- Persistent disk path is configured for SQLite and future R/Q/A JSON files.
- Backend deployment guide and example environment file are included.
- GitHub Actions backend unit tests passed on commit `88c8f184c57d93f60c3dca572a120ef132064de4`. The full Python test workflow and JavaScript syntax check also passed on commit `a44d5feb6b961866cc3ca1ba0a612dd1be068719`.

## Not yet complete / requires external setup or final phase
- The Render service has **not** been deployed from the user's hosting account. The owner must create the Blueprint and set the private owner username/password; no production API URL exists yet.
- The latest backend permission/approval changes have not yet been confirmed by a fresh CI run or live deployment.
- The approved 26 R/Q/A matrix payloads remain intentionally unuploaded. They will be imported in the final data phase into `/var/data/matrices/{R,Q,A}/n{order}.json`.
- No library matrix can be served until those JSON files are imported to the backend persistent disk.
- Final approval records a candidate decision; it does not automatically publish a candidate into the approved matrix library. Publication/import remains a separate owner-controlled step.
- SVG/PDF are currently for the displayed A in the builder and the selected matrix in the library. Full multi-file batch export for R, Q, and A in every format still needs completion.
- The interface does not yet provide a full user-facing code redemption/download flow for non-admin users; the secure backend endpoints are implemented.
- Production hardening still needs provider backup/restore rehearsal, rate limiting, monitoring, HTTPS verification, and a security review.

## Private matrix data layout for the final import
The repository is public, so do **not** commit protected R/Q/A payloads into GitHub Pages paths. That would bypass every access request and one-time code. Keep only the order index and non-sensitive documentation in the public repository. Import the matrix payloads to the backend's private persistent disk:
- R: `/var/data/matrices/R/n{n}.json`
- Q: `/var/data/matrices/Q/n{n}.json`
- A: `/var/data/matrices/A/n{n}.json`

Each file should contain an object with `order`, `type`, and `matrix` (square array). The library now retrieves matrix payloads only through the authenticated backend endpoints.
