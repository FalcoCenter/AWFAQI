"""Candidate lifecycle for imported and experimentally constructed matrices.

Candidates are deliberately separate from the approved library. Passing an audit
never approves a candidate automatically.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
from typing import Any

from .audit import AuditReport, audit_matrices
from .build import build_a


@dataclass
class Candidate:
    candidate_id: str
    order: int
    r_matrix: list[list[int]]
    q_matrix: list[list[int]]
    a_matrix: list[list[int]] | None = None
    source_kind: str = "manual"
    source_file: str | None = None
    source_sha256: str | None = None
    method: str = "manual"
    parent_candidate_ids: list[str] = field(default_factory=list)
    algorithm_version: str | None = None
    parameters: dict[str, Any] = field(default_factory=dict)
    seed: int | None = None
    status: str = "draft"
    audit: dict[str, Any] | None = None
    approval_status: str = "not_submitted"

    def canonical_payload(self) -> dict[str, Any]:
        """Return the exact matrix payload used for stable content hashing."""
        return {
            "order": self.order,
            "R": self.r_matrix,
            "Q": self.q_matrix,
            "A": self.a_matrix if self.a_matrix is not None else build_a(self.r_matrix, self.q_matrix),
        }

    def content_sha256(self) -> str:
        raw = json.dumps(self.canonical_payload(), sort_keys=True, separators=(",", ":"))
        return sha256(raw.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_candidate(candidate: Candidate) -> AuditReport:
    """Build A if absent, audit the candidate, and update lifecycle status.

    This function never approves a candidate.
    """
    if candidate.order != len(candidate.r_matrix):
        candidate.status = "audited_fail"
        report = AuditReport(order=candidate.order)
        report.add("candidate_order", False, "Candidate order does not match R dimensions.")
    else:
        if candidate.a_matrix is None:
            candidate.a_matrix = build_a(candidate.r_matrix, candidate.q_matrix)
        report = audit_matrices(candidate.r_matrix, candidate.q_matrix, candidate.a_matrix)
        candidate.status = "audited_pass" if report.passed else "audited_fail"
    candidate.audit = {
        "order": report.order,
        "passed": report.passed,
        "checks": dict(report.checks),
        "errors": list(report.errors),
        "content_sha256": candidate.content_sha256(),
    }
    return report
