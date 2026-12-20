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


def candidate():
    return Candidate(
        candidate_id="test-4x4",
        order=4,
        r_matrix=R4,
        q_matrix=Q4,
        source_kind="manual",
        method="unit-test",
    )


def test_evaluation_never_auto_approves():
    item = candidate()
    report = evaluate_candidate(item)
    assert report.passed is item.audit["passed"]
    assert item.status in {"audited_pass", "audited_fail"}
    assert item.approval_status == "not_submitted"


def test_approval_requires_passing_audit():
    item = candidate()
    evaluate_candidate(item)
    if item.status != "audited_pass":
        with pytest.raises(ValueError):
            approve_candidate(item, approved_by="test", repository_source_ingested=True)
    else:
        record = approve_candidate(item, approved_by="test", repository_source_ingested=True)
        assert record.audit_passed
        assert record.repository_source_ingested


def test_approval_requires_repository_ingestion():
    item = candidate()
    evaluate_candidate(item)
    if item.status == "audited_pass":
        with pytest.raises(ValueError, match="ingestion"):
            approve_candidate(item, approved_by="test", repository_source_ingested=False)


def test_approval_requires_identity():
    item = candidate()
    evaluate_candidate(item)
    if item.status == "audited_pass":
        with pytest.raises(ValueError, match="approved_by"):
            approve_candidate(item, approved_by=" ", repository_source_ingested=True)
