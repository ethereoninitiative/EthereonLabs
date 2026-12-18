"""Focused controls for Genesis Inquiry R1. Run directly with Python."""
import unittest

from genesis_inquiry_r1 import propose


class GenesisInquiryTrials(unittest.TestCase):
    def run_case(self, current=None, previous=None, expectations=None, dismissed=()):
        return propose(current=current or {}, previous=previous or {},
                       expectations=expectations or {}, dismissed=dismissed)

    def test_empty_and_stable_rest(self):
        self.assertIsNone(self.run_case()["candidate"])
        self.assertIsNone(self.run_case({"x": 1}, {"x": 1})["candidate"])

    def test_first_observation(self):
        self.assertEqual(self.run_case({"x": 1})["candidate"]["kind"], "unexplored")

    def test_changed_state(self):
        result = self.run_case({"x": 2}, {"x": 1})
        self.assertEqual(result["candidate"]["evidence"], {"prior": 1, "observed": 2})

    def test_missing_observation(self):
        self.assertEqual(self.run_case({}, {"x": 1})["candidate"]["kind"], "missing")
        self.assertEqual(self.run_case(expectations={"x": 1})["candidate"]["kind"], "missing")

    def test_disagreement_precedes_novelty(self):
        result = self.run_case({"x": 2, "y": 3}, {}, {"x": 1})
        self.assertEqual(result["candidate"]["kind"], "mismatch")
        self.assertEqual(result["eligible_count"], 3)

    def test_dismissal_and_changed_evidence(self):
        first = self.run_case({"x": 2}, {"x": 2}, {"x": 1})
        dismissed = [first["candidate"]["candidate_id"]]
        self.assertIsNone(self.run_case({"x": 2}, {"x": 2}, {"x": 1}, dismissed)["candidate"])
        self.assertIsNotNone(self.run_case({"x": 3}, {"x": 3}, {"x": 1}, dismissed)["candidate"])

    def test_determinism_and_no_authority(self):
        a = self.run_case({"a": 2, "b": 3})
        b = self.run_case({"b": 3, "a": 2})
        self.assertEqual(a, b)
        for key in ("authority_effect", "wake_requested", "intention_created"):
            self.assertIs(a[key], False)

    def test_type_sensitive_evidence(self):
        self.assertEqual(self.run_case({"x": True}, {"x": 1})["candidate"]["kind"], "changed")

    def test_invalid_input(self):
        for bad in ({"x": float("nan")}, {"x": []}, {"x": "a" * 513},
                    {str(i): i for i in range(65)}):
            with self.assertRaises(ValueError):
                self.run_case(bad)
        with self.assertRaises(ValueError):
            self.run_case(dismissed=["bad"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
