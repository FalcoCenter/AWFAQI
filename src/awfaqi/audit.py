"""Independent structural and mathematical validation for R, Q and A."""

from dataclasses import dataclass, field
from numbers import Integral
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
        self.checks[name] = bool(passed)
        if not passed and message:
            self.errors.append(message)


def _is_square(matrix: Sequence[Sequence[int]], n: int) -> bool:
    return len(matrix) == n and all(len(row) == n for row in matrix)


def _line_sums(matrix: Sequence[Sequence[int]]) -> list[int]:
    n = len(matrix)
    sums = [sum(row) for row in matrix]
    sums.extend(sum(matrix[i][j] for i in range(n)) for j in range(n))
    sums.extend((
        sum(matrix[i][i] for i in range(n)),
        sum(matrix[i][n - 1 - i] for i in range(n)),
    ))
    return sums


def _rank_lines_are_permutations(r: Sequence[Sequence[int]], n: int) -> bool:
    target = list(range(1, n + 1))
    lines = list(r)
    lines.extend([[r[i][j] for i in range(n)] for j in range(n)])
    lines.extend((
        [r[i][i] for i in range(n)],
        [r[i][n - 1 - i] for i in range(n)],
    ))
    try:
        return all(sorted(line) == target for line in lines)
    except TypeError:
        return False


def _values_in_range(matrix: Sequence[Sequence[int]], low: int, high: int) -> bool:
    try:
        return all(isinstance(v, Integral) and low <= v <= high for row in matrix for v in row)
    except TypeError:
        return False


def _each_rank_has_all_positions(r, q, n: int) -> bool:
    target = list(range(1, n + 1))
    try:
        for rank in target:
            positions = [q[i][j] for i in range(n) for j in range(n) if r[i][j] == rank]
            if sorted(positions) != target:
                return False
        return True
    except (TypeError, IndexError):
        return False


def _a_contains_all_values(a, n: int) -> bool:
    try:
        values = [v for row in a for v in row]
        return len(values) == n * n and sorted(values) == list(range(1, n * n + 1))
    except TypeError:
        return False


def audit_matrices(r_matrix, q_matrix, a_matrix=None) -> AuditReport:
    """Audit the AWFAQI rank-position construction.

    R: every row, column and both main diagonals are permutations of 1..n.
    Q: entries lie in 1..n; every row, column and both main diagonals
       sum to n(n+1)/2; within each R-rank, Q is a permutation of 1..n.
    A: A = n*(R-1)+Q, contains 1..n² once, and its required lines
       sum to n(n²+1)/2.
    """
    n = len(r_matrix)
    report = AuditReport(order=n)
    if n < 1 or not _is_square(r_matrix, n) or not _is_square(q_matrix, n):
        report.add("square_shapes", False, "R and Q must be non-empty square matrices of equal order.")
        return report

    expected_a = build_a(r_matrix, q_matrix)
    actual_a = expected_a if a_matrix is None else a_matrix
    if not _is_square(actual_a, n):
        report.add("A_shape", False, "A must have the same n×n dimensions as R and Q.")
        return report
    report.add("A_shape", True)

    source_constant = n * (n + 1) // 2
    magic_constant = n * (n * n + 1) // 2

    report.add("R_rank_line_permutations", _rank_lines_are_permutations(r_matrix, n),
               "Every row, column and both main diagonals of R must be permutations of 1..n.")
    report.add("Q_value_range", _values_in_range(q_matrix, 1, n),
               "Every Q entry must be an integer in 1..n.")
    report.add("Q_line_sums", all(x == source_constant for x in _line_sums(q_matrix)),
               f"Every row, column and both main diagonals of Q must sum to {source_constant}.")
    report.add("Q_positions_within_each_rank", _each_rank_has_all_positions(r_matrix, q_matrix, n),
               "Within each rank in R, the Q values must be 1..n exactly once.")
    report.add("distinct_RQ_pairs", len({(r_matrix[i][j], q_matrix[i][j]) for i in range(n) for j in range(n)}) == n*n,
               "All n² ordered (R,Q) pairs must be distinct.")
    report.add("A_matches_RQ", list(map(list, actual_a)) == expected_a,
               "A does not match A = n * (R - 1) + Q.")
    report.add("A_contains_1_to_n_squared", _a_contains_all_values(actual_a, n),
               "A must contain every integer 1..n² exactly once.")
    report.add("A_magic_sums", all(x == magic_constant for x in _line_sums(actual_a)),
               f"Every row, column and both main diagonals of A must sum to {magic_constant}.")
    return report
