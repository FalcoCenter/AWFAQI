import unittest
from app.engine import audit_pair, build_and_audit

class EngineAuditTests(unittest.TestCase):
    def test_rejects_non_square_matrix(self):
        with self.assertRaises(ValueError):
            audit_pair(2, [[1, 2]], [[1, 2], [2, 1]])

    def test_reports_each_acceptance_condition(self):
        result = build_and_audit(2, [[1, 2], [2, 1]], [[1, 2], [2, 1]])
        self.assertEqual(result["order"], 2)
        self.assertIn("Q_uses_each_position_once_inside_each_rank", result["checks"])
        self.assertIn("no_rank_repeats_in_A_rows_columns_or_diagonals", result["checks"])
        self.assertFalse(result["passed_full_audit"])

if __name__ == "__main__":
    unittest.main()
