# Approval Registry

This directory is reserved for the authoritative approved-library registry.

A rank is eligible only when:
1. Its original or generated R and Q files are committed to the repository.
2. A is rebuilt from those exact R and Q values and matches any supplied A.
3. The full current audit suite passes with no skipped required checks.
4. The audit report, source hashes, and provenance are stored.
5. Approval is explicitly recorded as a separate action.

An independent audit of a supplied archive is useful evidence, but it does not by itself mean that repository source ingestion and repository approval are complete.

Do not add experimental candidates here. They belong in a separate candidate/research store.
