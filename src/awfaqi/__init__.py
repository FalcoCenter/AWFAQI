"""AWFAQI: tools for constructing and auditing R/Q/A magic squares."""

from .audit import AuditReport, audit_matrices
from .build import build_a
from .candidates import Candidate, evaluate_candidate
from .approval import ApprovalRecord, approve_candidate
from .ingest import load_excel_candidate

__all__ = [
    "AuditReport", "audit_matrices", "build_a",
    "Candidate", "evaluate_candidate", "ApprovalRecord", "approve_candidate",
    "load_excel_candidate",
]
