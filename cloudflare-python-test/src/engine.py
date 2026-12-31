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

def audit_pair(n: int, R: list[list[int]], Q: list[list[int]]) -> dict[str, Any]:
    if type(n) is not int or not 2 <= n <= 1000:
        raise ValueError("order must be an integer between 2 and 1000")
    _square(R, n, "R")
    _square(Q, n, "Q")
    expected = set(range(1, n + 1))
    r_lines = _lines(R)
    q_lines = _lines(Q)
    r_valid = all(len(set(line)) == n and set(line) == expected for line in r_lines)
    q_target = n * (n + 1) // 2
    q_range = all(1 <= v <= n for row in Q for v in row)
    q_sums = all(sum(line) == q_target for line in q_lines)
    A = [[n * (R[i][j] - 1) + Q[i][j] for j in range(n)] for i in range(n)]
    values = [v for row in A for v in row]
    a_unique = len(set(values)) == n * n and set(values) == set(range(1, n * n + 1))
    magic = n * (n * n + 1) // 2
    a_lines = _lines(A)
    a_magic = all(sum(line) == magic for line in a_lines)
    rank_lines = [[(v - 1) // n + 1 for v in line] for line in a_lines]
    no_rank_repeats = all(len(set(line)) == n for line in rank_lines)
    per_rank_positions = {}
    for rank in range(1, n + 1):
        positions = [Q[i][j] for i in range(n) for j in range(n) if R[i][j] == rank]
        per_rank_positions[str(rank)] = len(positions) == n and set(positions) == expected
    q_per_rank = all(per_rank_positions.values())
    checks = {
        "R_rows_columns_and_both_diagonals_are_permutations": r_valid,
        "Q_values_are_in_range_1_to_n": q_range,
        "Q_rows_columns_and_both_diagonals_have_magic_sum": q_sums,
        "Q_uses_each_position_once_inside_each_rank": q_per_rank,
        "A_contains_every_integer_1_to_n_squared_once": a_unique,
        "A_rows_columns_and_both_diagonals_have_magic_sum": a_magic,
        "no_rank_repeats_in_A_rows_columns_or_diagonals": no_rank_repeats,
    }
    return {"order": n, "R": R, "Q": Q, "A": A, "magic_constant": magic,
            "rank_magic_constant": n * (n + 1) // 2, "checks": checks,
            "rank_position_details": per_rank_positions,
            "passed_full_audit": all(checks.values())}

def build_and_audit(n: int, R: list[list[int]], Q: list[list[int]]) -> dict[str, Any]:
    result = audit_pair(n, R, Q)
    result["notice"] = "A passing result is a candidate; final repository approval is a separate owner action."
    return result

def compose_pairs(outer: dict[str, Any], inner: dict[str, Any]) -> dict[str, Any]:
    m, k = outer["order"], inner["order"]
    if m * k > 1000:
        raise ValueError("composed order exceeds the supported limit of 1000")
    outer_audit = audit_pair(m, outer["R"], outer["Q"])
    inner_audit = audit_pair(k, inner["R"], inner["Q"])
    if not outer_audit["passed_full_audit"] or not inner_audit["passed_full_audit"]:
        raise ValueError("both component pairs must pass the full audit before composition")
    n = m * k
    R = [[k * (outer["R"][i // k][j // k] - 1) + inner["R"][i % k][j % k]
          for j in range(n)] for i in range(n)]
    Q = [[k * (outer["Q"][i // k][j // k] - 1) + inner["Q"][i % k][j % k]
          for j in range(n)] for i in range(n)]
    result = audit_pair(n, R, Q)
    result["composition"] = {"rule": "block_rank_position_product", "outer_order": m, "inner_order": k}
    result["component_audits"] = {"outer": outer_audit["checks"], "inner": inner_audit["checks"]}
    result["passed_full_audit"] = result["passed_full_audit"]
    return result
