from awfaqi import audit_matrices, build_a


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


def test_audit_reports_invalid_source_sums():
    r = [[1, 2], [2, 1]]
    q = [[1, 2], [2, 1]]
    report = audit_matrices(r, q)
    assert not report.passed
    assert "R_line_sums" in report.checks
