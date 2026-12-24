from __future__ import annotations
from typing import Any

def _square(matrix: list[list[int]], n: int, name: str) -> None:
    if not isinstance(matrix, list) or len(matrix) != n:
        raise ValueError(f"{name} must have exactly {n} rows")
    if any(not isinstance(row, list) or len(row) != n for row in matrix):
        raise ValueError(f"{name} must be a square {n}x{n} matrix")
    if any(type(v) is not int for row in matrix for v in row):
        raise ValueError(f"{name} must contain integers only")

def _lines(matrix: list[list[int]]) -> list[list[int]]:
    n = len(matrix)
    return (matrix + [[matrix[i][j] for i in range(n)] for j in range(n)]
            + [[matrix[i][i] for i in range(n)],
               [matrix[i][n - 1 - i] for i in range(n)]])

def build_and_audit(n: int, R: list[list[int]], Q: list[list[int]]) -> dict[str, Any]:
    if type(n) is not int or not 2 <= n <= 100:
        raise ValueError("n must be an integer between 2 and 100")
    _square(R, n, "R")
    _square(Q, n, "Q")
    expected = set(range(1, n + 1))
    r_valid = all(set(line) == expected and len(set(line)) == n for line in _lines(R))
    q_target = n * (n + 1) // 2
    q_valid = (all(sum(line) == q_target for line in _lines(Q))
               and all(1 <= v <= n for row in Q for v in row))
    A = [[n * (R[i][j] - 1) + Q[i][j] for j in range(n)] for i in range(n)]
    values = [v for row in A for v in row]
    a_unique = len(set(values)) == n * n and set(values) == set(range(1, n * n + 1))
    magic = n * (n * n + 1) // 2
    a_magic = all(sum(line) == magic for line in _lines(A))
    checks = {
        "R_rows_columns_diagonals_are_permutations": r_valid,
        "Q_rows_columns_diagonals_have_expected_sum": q_valid,
        "A_contains_1_to_n_squared_once": a_unique,
        "A_rows_columns_diagonals_are_magic": a_magic,
    }
    return {"order": n, "R": R, "Q": Q, "A": A,
            "magic_constant": magic, "checks": checks,
            "passed_preliminary_audit": all(checks.values()),
            "notice": "Preliminary engine checks only; repository approval requires the full project audit."}
