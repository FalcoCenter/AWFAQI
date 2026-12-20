"""Explicit approval gate for the AWFAQI reference library."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from .candidates import Candidate


@dataclass(frozen=True)
class ApprovalRecord:
    candidate_id: str
    content_sha256: str
    approved_by: str
    approved_at: str
    audit_passed: bool
    repository_source_ingested: bool


def approve_candidate(
    candidate: Candidate,
    *,
    approved_by: str,
    repository_source_ingested: bool,
) -> ApprovalRecord:
    """Approve only a passing candidate whose exact source is stored in-repo.

    Approval is intentionally explicit and separate from candidate evaluation.
    """
    if not approved_by.strip():
        raise ValueError("approved_by is required for an approval record.")
    if candidate.status != "audited_pass" or not candidate.audit or not candidate.audit.get("passed"):
        raise ValueError("Only candidates with a complete passing audit can be approved.")
    if not repository_source_ingested:
        raise ValueError("Repository source ingestion is required before approval.")
    if candidate.approval_status == "approved":
        raise ValueError("Candidate is already approved; create a new immutable record instead.")

    candidate.approval_status = "approved"
    return ApprovalRecord(
        candidate_id=candidate.candidate_id,
        content_sha256=candidate.content_sha256(),
        approved_by=approved_by.strip(),
        approved_at=datetime.now(timezone.utc).isoformat(),
        audit_passed=True,
        repository_source_ingested=True,
    )
