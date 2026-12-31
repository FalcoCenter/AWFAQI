# AWFAQI Python Worker compatibility test

This directory is an isolated test harness. It does not replace or modify the production backend or GitHub Pages site.

## Purpose
- Run the existing AWFAQI `engine.py` logic unchanged under Cloudflare Python Workers.
- Expose temporary test endpoints for mathematical audit and composition.
- Measure CPU usage and compare outputs against the original backend.

## Local test
Install uv, then run:

```sh
uv run pywrangler dev
```

Endpoints:
- `GET /health`
- `POST /test/audit`
- `POST /test/compose`

These endpoints are intentionally for isolated compatibility testing only. Do not deploy this test worker publicly with real or private matrix data. Authentication, D1, R2 and production access controls are not included in this harness.

The engine source is copied from `backend/app/engine.py` without algorithm changes. Keep the two copies synchronized until parity tests pass.
