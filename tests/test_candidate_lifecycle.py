import pytest

from awfaqi.approval import approve_candidate
from awfaqi.candidates import Candidate, evaluate_candidate


R4 = [
    [1, 2, 3, 4],
    [3, 4, 1, 2],
    [2, 1, 4, 3],
    [4, 3, 2, 1],
]
Q4 = [
    [1, 2, 3, 4],
    [2, 1, 4, 3],
    [3, 4, 1, 2],
    [4, 3, 2, 1],
]


def candidate(**overrides):
    values = {
        "candidate_id": "test-4x4",
        "order": 4,
        "r_matrix": R4,
        "q_matrix": Q4,
        "source_kind": "manual",
        "method": "unit-test",
    }
    values.update(overrides)
    return Candidate(**values)


def test_evaluation_never_auto_approves():
    item = candidate()
    report = evaluate_candidate(item)
    assert item.status == "audited_fail"  # This fixture is deliberately not an approved square.
    assert report.passed is False
    assert item.audit["passed"] is False
    assert item.approval_status == "not_submitted"
    assert len(item.audit["checks"]) == 18


def test_order_mismatch_is_reported_without_crashing():
    item = candidate(order=5)
    report = evaluate_candidate(item)
    assert item.status == "audited_fail"
    assert report.checks["candidate_order"] is False
    assert any("order" in message.lower() for message in report.errors)


def test_malformed_q_shape_is_reported_without_crashing():
    item = candidate(q_matrix=[[1, 2], [3, 4]])
    report = evaluate_candidate(item)
    assert item.status == "audited_fail"
    assert report.checks["square_shapes"] is False
    assert item.audit["content_sha256"]


def test_approval_rejects_failed_audit():
    item = candidate()
    evaluate_candidate(item)
    with pytest.raises(ValueError, match="passing audit"):
        approve_candidate(item, approved_by="test", repository_source_ingested=True)


def test_approval_requires_repository_ingestion_for_a_passing_candidate():
    # Approval is tested with a controlled, explicit passing audit state.
    item = candidate()
    item.status = "audited_pass"
    item.audit = {"passed": True}
    with pytest.raises(ValueError, match="ingestion"):
        approve_candidate(item, approved_by="test", repository_source_ingested=False)


def test_approval_requires_identity():
    item = candidate()
    item.status = "audited_pass"
    item.audit = {"passed": True}
    with pytest.raises(ValueError, match="approved_by"):
        approve_candidate(item, approved_by=" ", repository_source_ingested=True)


def test_approval_rejects_candidate_mutated_after_audit():
    item = candidate()
    item.status = "audited_pass"
    item.audit = {
        "passed": True,
        "content_sha256": item.content_sha256(),
        "checks": {f"check_{index}": True for index in range(18)},
    }
    item.r_matrix[0][0] = 99
    with pytest.raises(ValueError, match="changed after its audit"):
        approve_candidate(item, approved_by="test", repository_source_ingested=True)


def test_boolean_values_are_not_accepted_as_matrix_integers():
    r = [row[:] for row in R4]
    r[0][0] = True
    item = candidate(r_matrix=r)
    report = evaluate_candidate(item)
    assert item.status == "audited_fail"
    assert report.checks["integer_source_values"] is False
