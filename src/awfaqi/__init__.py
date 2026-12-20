"""AWFAQI: tools for constructing and auditing R/Q/A magic squares."""

from .audit import AuditReport, audit_matrices
from .build import build_a

__all__ = ["AuditReport", "audit_matrices", "build_a"]
