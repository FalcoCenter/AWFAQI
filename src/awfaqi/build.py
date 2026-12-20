"""Build the final A matrix from source matrices R and Q."""

from collections.abc import Sequence


def build_a(r_matrix: Sequence[Sequence[int]], q_matrix: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return A where A[i][j] = n * (R[i][j] - 1) + Q[i][j]."""
    n = len(r_matrix)
    if n == 0 or len(q_matrix) != n:
        raise ValueError("R and Q must be non-empty matrices of the same size.")
    for matrix in (r_matrix, q_matrix):
        if len(matrix) != n or any(len(row) != n for row in matrix):
            raise ValueError("R and Q must both be square matrices of the same size.")
    return [[n * (int(r_matrix[i][j]) - 1) + int(q_matrix[i][j]) for j in range(n)] for i in range(n)]
