from awfaqi import audit_matrices, build_a


R6 = [
    [1, 2, 3, 4, 5, 6],
    [5, 3, 6, 1, 2, 4],
    [4, 6, 2, 5, 1, 3],
    [2, 5, 4, 6, 3, 1],
    [6, 1, 5, 3, 4, 2],
    [3, 4, 1, 2, 6, 5],
]
Q6 = [
    [1, 6, 2, 5, 2, 5],
    [5, 6, 1, 4, 4, 1],
    [3, 2, 3, 3, 6, 4],
    [5, 1, 6, 3, 3, 3],
    [6, 2, 4, 5, 2, 2],
    [1, 4, 5, 1, 4, 6],
]


def test_build_a_formula():
    r = [[1, 2], [2, 1]]
    q = [[1, 2], [2, 1]]
    assert build_a(r, q) == [[1, 4], [4, 1]]


def test_rejects_non_square_input():
    try:
        build_a([[1, 2]], [[1, 2]])
    except ValueError:
        return
    raise AssertionError("Expected ValueError")


def test_known_6x6_rank_position_example_passes():
    report = audit_matrices(R6, Q6)
    assert report.passed, report.errors


def test_tampered_a_is_rejected():
    a = build_a(R6, Q6)
    a[0][0] += 1
    report = audit_matrices(R6, Q6, a)
    assert not report.passed
    assert report.checks["A_matches_RQ"] is False
