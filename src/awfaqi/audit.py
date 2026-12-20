"""Independent structural and mathematical validation for R, Q and A."""

from dataclasses import dataclass, field
from collections.abc import Sequence
from .build import build_a


@dataclass
class AuditReport:
    order: int
    checks: dict[str, bool] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return bool(self.checks) and all(self.checks.values()) and not self.errors

    def add(self, name: str, passed: bool, message: str | None = None) -> None:
        self.checks[name] = passed
        if not passed and message:
            self.errors.append(message)


def _is_square(matrix: Sequence[Sequence[int]], n: int) -> bool:
    return len(matrix) == n and all(len(row) == n for row in matrix)


def _is_normal(matrix: Sequence[Sequence[int]], n: int) -> bool:
    try:
        values = [int(value) for row in matrix for value in row]
        return len(values) == n * n and sorted(values) == list(range(1, n * n + 1))
    except (TypeError, ValueError):
        return False


def _line_sums(matrix: Sequence[Sequence[int]]) -> list[int]:
    n = len(matrix)
    sums = [sum(row) for row in matrix]
    sums.extend(sum(matrix[i][j] for i in range(n)) for j in range(n))
    sums.append(sum(matrix[i][i] for i in range(n)))
    sums.append(sum(matrix[i][n - 1 - i] for i in range(n)))
    return sums


def _rank_lines_unique(r: Sequence[Sequence[int]]) -> bool:
    n = len(r)
    lines = list(r)
    lines.extend([[r[i][j] for i in range(n)] for j in range(n)])
    lines.extend(([r[i][i] for i in range(n)], [r[i][n - 1 - i] for i in range(n)]))
    return all(len(set(line)) == n for line in lines)


def audit_matrices(r_matrix, q_matrix, a_matrix=None) -> AuditReport:
    """Audit R/Q/A using the currently recorded AWFAQI rules."""
    n = len(r_matrix)
    report = AuditReport(order=n)
    if n < 1 or not _is_square(r_matrix, n) or not _is_square(q_matrix, n):
        report.add("square_shapes", False, "R and Q must be non-empty square matrices of equal order.")
        return report

    expected_a = build_a(r_matrix, q_matrix)
    actual_a = expected_a if a_matrix is None else a_matrix
    report.add("A_shape", _is_square(actual_a, n), "A must be an order-n square.")
    if not _is_square(actual_a, n):
        return report

    source_constant = n * (n + 1) // 2
    magic_constant = n * (n * n + 1) // 2
    for name, matrix in (("R", r_matrix), ("Q", q_matrix)):
        report.add(f"{name}_normal", _is_normal(matrix, n), f"{name} must contain 1..n exactly once.")
        report.add(f"{name}_line_sums", all(x == source_constant for x in _line_sums(matrix)),
                   f"Every row, column and both main diagonals of {name} must sum to {source_constant}.")

    report.add("A_matches_RQ", list(map(list, actual_a)) == expected_a, "A does not match A = n * (R - 1) + Q.")
    report.add("A_normal", _is_normal(actual_a, n * n), "A must contain 1..n² exactly once.")
    report.add("A_magic_sums", all(x == magic_constant for x in _line_sums(actual_a)),
               f"Every row, column and both main diagonals of A must sum to {magic_constant}.")
    report.add("rank_uniqueness", _rank_lines_unique(r_matrix),
               "Rank labels must be unique in every row, column and both main diagonals.")
    return report
