import copy
import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from server import (  # noqa: E402
    DEMO_DIR,
    BadRequest,
    DemoHandler,
    ReviewRejected,
    UnknownCase,
    assess,
    load_cases,
    review_case,
    validate_cases,
)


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
        self.assertEqual(review_case(self.cases, "SYN-1058", "escalate")["action"], "escalate")

    def test_bad_input_is_distinguished_from_refusal(self) -> None:
        with self.assertRaises(BadRequest):
            review_case(self.cases, "SYN-1042", "write-payment")
        with self.assertRaises(BadRequest):
            review_case(self.cases, None, "approve")
        with self.assertRaises(UnknownCase):
            review_case(self.cases, "SYN-9999", "approve")


class AssessmentTests(unittest.TestCase):
    """The decision state is computed from the evidence, so changing the
    evidence must change the state: no stored label to fall back on."""

    def setUp(self) -> None:
        raw = json.loads((DEMO_DIR / "cases.json").read_text(encoding="utf-8"))
        self.raw = {case["id"]: case for case in raw}

    def test_states_are_derived_not_stored(self) -> None:
        for case in self.raw.values():
            self.assertNotIn("recommendationClass", case)
        states = {cid: assess(case)["recommendationClass"] for cid, case in self.raw.items()}
        self.assertEqual(states, {"SYN-1042": "covered", "SYN-1058": "mixed", "SYN-1071": "insufficient"})

    def test_adding_contradicting_evidence_blocks_a_clean_case(self) -> None:
        case = copy.deepcopy(self.raw["SYN-1042"])
        case["evidence"].append(
            {"id": "CCTV-1042", "section": "Log", "title": "Synthetic camera log", "stance": "contradicts",
             "text": "No entry to the storage room recorded on the reported date."}
        )
        result = assess(case)
        self.assertEqual(result["recommendationClass"], "mixed")
        self.assertIn("CCTV-1042", result["alert"]["text"])

    def test_removing_the_contradiction_unblocks_it(self) -> None:
        case = copy.deepcopy(self.raw["SYN-1058"])
        for item in case["evidence"]:
            item["stance"] = "supports"
        self.assertEqual(assess(case)["recommendationClass"], "covered")

    def test_binding_the_policy_version_resolves_ambiguity(self) -> None:
        case = copy.deepcopy(self.raw["SYN-1071"])
        self.assertEqual(assess(case)["recommendationClass"], "insufficient")
        case["policyVersion"] = "2026"
        self.assertEqual(assess(case)["recommendationClass"], "covered")

    def test_missing_stance_is_a_validation_error(self) -> None:
        case = copy.deepcopy(self.raw["SYN-1042"])
        del case["evidence"][0]["stance"]
        self.assertTrue(any("stance" in error for error in validate_cases([case])))


class HttpTests(unittest.TestCase):
    """The browser's disabled button is not the control; the API is."""

    @classmethod
    def setUpClass(cls) -> None:
        DemoHandler.cases = load_cases()
        DemoHandler.log_message = lambda *args: None
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), partial(DemoHandler, directory=str(DEMO_DIR)))
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, body: bytes) -> tuple[int, dict]:
        request = urllib.request.Request(
            self.base + "/api/reviews", data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def test_status_codes(self) -> None:
        def review(case_id, action):
            return json.dumps({"caseId": case_id, "action": action}).encode()

        self.assertEqual(self.post(review("SYN-1042", "approve"))[0], 200)
        self.assertEqual(self.post(review("SYN-1058", "approve"))[0], 409)
        self.assertEqual(self.post(review("SYN-9999", "approve"))[0], 404)
        self.assertEqual(self.post(review("SYN-1042", "delete"))[0], 400)
        self.assertEqual(self.post(b"[1, 2]")[0], 400)
        self.assertEqual(self.post(b"{not json")[0], 400)


if __name__ == "__main__":
    unittest.main()
