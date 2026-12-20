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
    try:
        return len(matrix) == n and all(len(row) == n for row in matrix)
    except TypeError:
        return False


def _lines(matrix):
    n = len(matrix)
    return (
        list(matrix),
        [[matrix[i][j] for i in range(n)] for j in range(n)],
        [[matrix[i][i] for i in range(n)]],
        [[matrix[i][n - 1 - i] for i in range(n)]],
    )


def _all_integer_values(matrix) -> bool:
    return all(isinstance(value, Integral) and not isinstance(value, bool) for row in matrix for value in row)


def _permutation_lines(matrix, n):
    target = list(range(1, n + 1))
    rows, columns, main, anti = _lines(matrix)
    return (
        all(sorted(line) == target for line in rows),
        all(sorted(line) == target for line in columns),
        sorted(main[0]) == target,
        sorted(anti[0]) == target,
    )


def _sum_lines(matrix, expected):
    rows, columns, main, anti = _lines(matrix)
    return (
        all(sum(line) == expected for line in rows),
        all(sum(line) == expected for line in columns),
        sum(main[0]) == expected,
        sum(anti[0]) == expected,
    )


def _rank_lines_distinct(a, n):
    ranks = [[(value - 1) // n + 1 for value in row] for row in a]
    return all(all(len(set(line)) == n for line in group) for group in _lines(ranks)[0:2]) and all(
        len(set(line)) == n for group in _lines(ranks)[2:] for line in group
    )


def audit_matrices(r_matrix, q_matrix, a_matrix=None) -> AuditReport:
    """Run the 18 explicit AWFAQI checks on R, Q and the derived A."""
    try:
        n = len(r_matrix)
    except TypeError:
        n = 0
    report = AuditReport(order=n)
    if n < 1 or not _is_square(r_matrix, n) or not _is_square(q_matrix, n):
        report.add("square_shapes", False, "R and Q must be non-empty square matrices of equal order.")
        return report

    if not _all_integer_values(r_matrix) or not _all_integer_values(q_matrix):
        report.add("integer_source_values", False, "Every R and Q entry must be an integer.")
        return report

    expected_a = build_a(r_matrix, q_matrix)
    actual_a = expected_a if a_matrix is None else a_matrix
    if not _is_square(actual_a, n):
        report.add("A_shape", False, "A must have the same n×n dimensions as R and Q.")
        return report

    source_constant = n * (n + 1) // 2
    magic_constant = n * (n * n + 1) // 2
    target = list(range(1, n + 1))

    r_rows, r_columns, r_main, r_anti = _permutation_lines(r_matrix, n)
    report.add("R_rows_permutations", r_rows, "Every R row must be a permutation of 1..n.")
    report.add("R_columns_permutations", r_columns, "Every R column must be a permutation of 1..n.")
    report.add("R_main_diagonal_permutation", r_main, "The main diagonal of R must be a permutation of 1..n.")
    report.add("R_anti_diagonal_permutation", r_anti, "The anti-diagonal of R must be a permutation of 1..n.")

    q_range = all(1 <= value <= n for row in q_matrix for value in row)
    report.add("Q_range", q_range, "Every Q entry must be in 1..n.")
    q_rows, q_columns, q_main, q_anti = _sum_lines(q_matrix, source_constant)
    report.add("Q_rows_sum", q_rows, f"Every Q row must sum to {source_constant}.")
    report.add("Q_columns_sum", q_columns, f"Every Q column must sum to {source_constant}.")
    report.add("Q_main_diagonal_sum", q_main, f"The main diagonal of Q must sum to {source_constant}.")
    report.add("Q_anti_diagonal_sum", q_anti, f"The anti-diagonal of Q must sum to {source_constant}.")

    each_rank_positions = all(
        sorted(q_matrix[i][j] for i in range(n) for j in range(n) if r_matrix[i][j] == rank) == target
        for rank in target
    )
    report.add("Q_each_rank_positions", each_rank_positions, "Within each R rank, Q must contain 1..n exactly once.")

    pairs_unique = len({(r_matrix[i][j], q_matrix[i][j]) for i in range(n) for j in range(n)}) == n * n
    report.add("RQ_pairs_unique", pairs_unique, "All n² ordered (R,Q) pairs must be distinct.")

    formula_matches = list(map(list, actual_a)) == expected_a
    report.add("A_formula", formula_matches, "A must equal n*(R-1)+Q.")
    a_values = [value for row in actual_a for value in row]
    a_normal = (
        len(a_values) == n * n
        and all(isinstance(value, Integral) and not isinstance(value, bool) for value in a_values)
        and sorted(a_values) == list(range(1, n * n + 1))
    )
    report.add("A_normal", a_normal, "A must contain every integer 1..n² exactly once.")

    a_rows, a_columns, a_main, a_anti = _sum_lines(actual_a, magic_constant)
    report.add("A_rows_magic", a_rows, f"Every A row must sum to {magic_constant}.")
    report.add("A_columns_magic", a_columns, f"Every A column must sum to {magic_constant}.")
    report.add("A_main_diagonal_magic", a_main, f"The main diagonal of A must sum to {magic_constant}.")
    report.add("A_anti_diagonal_magic", a_anti, f"The anti-diagonal of A must sum to {magic_constant}.")

    try:
        rank_lines_distinct = _rank_lines_distinct(actual_a, n)
    except (TypeError, ValueError):
        rank_lines_distinct = False
    report.add("A_rank_line_distinct", rank_lines_distinct, "No rank may repeat in any A row, column or main diagonal.")
    return report
