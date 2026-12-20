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

def test_audit_reports_all_18_explicit_checks():
    report = audit_matrices(R6, Q6)
    assert len(report.checks) == 18
    assert report.passed


def test_non_integer_source_values_are_rejected():
    r = [row[:] for row in R6]
    r[0][0] = 1.5
    report = audit_matrices(r, Q6)
    assert not report.passed
    assert report.checks["integer_source_values"] is False


def test_rank_repetition_in_a_line_is_rejected():
    r = [row[:] for row in R6]
    q = [row[:] for row in Q6]
    # Corrupt A directly while preserving its dimensions.
    a = build_a(r, q)
    a[0][0] = a[0][1]
    report = audit_matrices(r, q, a)
    assert not report.passed
    assert report.checks["A_rank_line_distinct"] is False
