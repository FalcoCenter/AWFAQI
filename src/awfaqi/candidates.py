"""Candidate lifecycle for imported and experimentally constructed matrices.

Candidates are deliberately separate from the approved library. Passing an audit
never approves a candidate.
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
        """Return source matrices and A without masking malformed input."""
        derived_a = self.a_matrix
        if derived_a is None:
            try:
                derived_a = build_a(self.r_matrix, self.q_matrix)
            except (TypeError, ValueError, IndexError):
                derived_a = None
        return {
            "order": self.order,
            "R": self.r_matrix,
            "Q": self.q_matrix,
            "A": derived_a,
        }

    def content_sha256(self) -> str:
        raw = json.dumps(
            self.canonical_payload(),
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )
        return sha256(raw.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_candidate(candidate: Candidate) -> AuditReport:
    """Audit a candidate safely; never approve it as a side effect."""
    try:
        actual_order = len(candidate.r_matrix)
    except TypeError:
        actual_order = 0

    report = audit_matrices(
        candidate.r_matrix,
        candidate.q_matrix,
        candidate.a_matrix,
    )
    if candidate.order != actual_order:
        report.add(
            "candidate_order",
            False,
            "Candidate order does not match the number of rows in R.",
        )
    if candidate.a_matrix is None and report.checks.get("square_shapes", True):
        # Only derive A after the source shape checks have passed.
        try:
            candidate.a_matrix = build_a(candidate.r_matrix, candidate.q_matrix)
        except (TypeError, ValueError, IndexError):
            # audit_matrices already reports malformed source dimensions/values.
            pass

    candidate.status = "audited_pass" if report.passed and candidate.order == actual_order else "audited_fail"
    candidate.audit = {
        "order": report.order,
        "passed": candidate.status == "audited_pass",
        "checks": dict(report.checks),
        "errors": list(report.errors),
        "content_sha256": candidate.content_sha256(),
    }
    return report
