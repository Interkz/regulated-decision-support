import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from server import ReviewRejected, load_cases, review_case, validate_cases  # noqa: E402


class ControlStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = load_cases()

    def test_case_set_is_structurally_valid(self) -> None:
        self.assertEqual(validate_cases(self.cases), [])

    def test_every_draft_assertion_has_a_citation(self) -> None:
        for case in self.cases:
            for assertion in case["reasoning"]:
                self.assertTrue(assertion["cites"], case["id"])

    def test_complete_case_can_be_approved(self) -> None:
        result = review_case(self.cases, "SYN-1042", "approve")
        self.assertEqual(result["action"], "approve")
        self.assertIn("No external write", result["message"])

    def test_conflicting_case_cannot_be_approved(self) -> None:
        with self.assertRaisesRegex(ReviewRejected, "complete, non-conflicting"):
            review_case(self.cases, "SYN-1058", "approve")

    def test_ambiguous_policy_version_cannot_be_approved(self) -> None:
        with self.assertRaisesRegex(ReviewRejected, "complete, non-conflicting"):
            review_case(self.cases, "SYN-1071", "approve")

    def test_conflicting_case_can_be_escalated(self) -> None:
        result = review_case(self.cases, "SYN-1058", "escalate")
        self.assertEqual(result["action"], "escalate")

    def test_unknown_action_is_rejected(self) -> None:
        with self.assertRaisesRegex(ReviewRejected, "Unsupported"):
            review_case(self.cases, "SYN-1042", "write-payment")


if __name__ == "__main__":
    unittest.main()
