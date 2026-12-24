import unittest
from app.engine import audit_pair, build_and_audit, compose_pairs

R4 = [[1,2,3,4],[3,4,1,2],[4,3,2,1],[2,1,4,3]]
Q4 = [[1,2,3,4],[4,3,2,1],[2,1,4,3],[3,4,1,2]]

class EngineAuditTests(unittest.TestCase):
    def test_rejects_non_square_matrix(self):
        with self.assertRaises(ValueError):
            audit_pair(2, [[1, 2]], [[1, 2], [2, 1]])

    def test_full_audit_accepts_verified_4x4_pair(self):
        result = build_and_audit(4, R4, Q4)
        self.assertTrue(result["passed_full_audit"], result["checks"])
        self.assertEqual(result["magic_constant"], 34)
        self.assertEqual(result["A"], [[1,6,11,16],[12,15,2,5],[14,9,8,3],[7,4,13,10]])

    def test_block_composition_builds_audited_16x16_pair(self):
        component = {"order":4,"R":R4,"Q":Q4}
        result = compose_pairs(component, component)
        self.assertEqual(result["order"],16)
        self.assertTrue(result["passed_full_audit"], result["checks"])
        self.assertEqual(result["magic_constant"], 16 * (16 * 16 + 1) // 2)

    def test_rejects_invalid_component_before_composition(self):
        component = {"order":4,"R":R4,"Q":[[1,2,3,4],[2,1,4,3],[3,4,1,2],[4,3,2,1]]}
        with self.assertRaises(ValueError):
            compose_pairs(component, component)

if __name__ == "__main__":
    unittest.main()
