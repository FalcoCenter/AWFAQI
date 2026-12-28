import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from app.main import audit_experiment_payload, repository_sources_match
from app.engine import build_and_audit

R4 = [[1,2,3,4],[3,4,1,2],[4,3,2,1],[2,1,4,3]]
Q4 = [[1,2,3,4],[4,3,2,1],[2,1,4,3],[3,4,1,2]]


class ExperimentAuditTests(unittest.TestCase):
    def test_valid_build_payload_is_reaudited_and_passes(self):
        result = build_and_audit(4, R4, Q4)
        payload = {"order": 4, "R": R4, "Q": Q4, "A": result["A"]}
        self.assertTrue(audit_experiment_payload("build", payload))

    def test_tampered_final_matrix_is_rejected(self):
        result = build_and_audit(4, R4, Q4)
        bad_a = [row[:] for row in result["A"]]
        bad_a[0][0] += 1
        payload = {"order": 4, "R": R4, "Q": Q4, "A": bad_a}
        self.assertFalse(audit_experiment_payload("build", payload))

    def test_missing_or_invalid_source_matrices_are_rejected(self):
        self.assertFalse(audit_experiment_payload("build", {"order": 4, "R": R4}))
        self.assertFalse(audit_experiment_payload("build", {"order": 4, "R": R4, "Q": [[1]]}))

    def test_generic_research_payload_cannot_be_approved_as_a_matrix(self):
        self.assertFalse(audit_experiment_payload("research", {"order": 4, "R": R4, "Q": Q4}))

 
    def test_approval_source_gate_requires_exact_private_r_and_q_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for kind, matrix in (("R", R4), ("Q", Q4)):
                directory = root / kind
                directory.mkdir()
                (directory / "n4.json").write_text(
                    json.dumps({"order": 4, "type": kind, "matrix": matrix}),
                    encoding="utf-8",
                )
            with patch("app.main.MATRIX_ROOT", root):
                self.assertTrue(repository_sources_match(4, R4, Q4))
                self.assertFalse(repository_sources_match(4, R4, [[1,2,3,4]]))

    def test_approval_source_gate_rejects_missing_private_files(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("app.main.MATRIX_ROOT", Path(folder)):
                self.assertFalse(repository_sources_match(4, R4, Q4))


if __name__ == "__main__":
    unittest.main()
