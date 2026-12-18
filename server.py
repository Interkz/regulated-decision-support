"""Zero-dependency local API for the synthetic decision-support demo."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DEMO_DIR = ROOT / "demo"
CASES_PATH = DEMO_DIR / "cases.json"
ALLOWED_ACTIONS = {"approve", "revision", "escalate"}
STANCES = {"supports", "contradicts"}
MAX_BODY_BYTES = 10_000


class BadRequest(ValueError):
    """The request itself is malformed (HTTP 400)."""


class UnknownCase(LookupError):
    """No case has the requested id (HTTP 404)."""


class ReviewRejected(ValueError):
    """The action is well-formed but crosses the human-control boundary (HTTP 409)."""


def assess(case: dict[str, Any]) -> dict[str, Any]:
    """Derive the decision state from the evidence, never from a stored label.

    - insufficient: a policy cited in more than one version, while the case
      record does not bind which version applies.
    - mixed: at least one evidence item contradicts the draft.
    - covered: otherwise.
    """
    evidence = case.get("evidence", [])
    versions: dict[str, set[str]] = defaultdict(set)
    for item in evidence:
        if item.get("policy"):
            versions[item["policy"]].add(item["version"])
    ambiguous = {name: sorted(v) for name, v in versions.items() if len(v) > 1}
    if ambiguous and not case.get("policyVersion"):
        name, candidates = next(iter(ambiguous.items()))
        return {
            "recommendationClass": "insufficient",
            "alert": {
                "kind": "blocked",
                "text": (
                    f"Fail-closed control: {name} is cited in versions {' and '.join(candidates)}, "
                    "and the case record does not say which applied on the loss date. "
                    "No coverage recommendation may be approved."
                ),
            },
        }

    contradicting = [item for item in evidence if item.get("stance") == "contradicts"]
    if contradicting:
        sources = ", ".join(f"{item['title']} ({item['id']} {item['section']})" for item in contradicting)
        return {
            "recommendationClass": "mixed",
            "alert": {
                "kind": "warning",
                "text": f"Contradicting evidence: {sources}. Approval is disabled until a specialist resolves it.",
            },
        }

    return {"recommendationClass": "covered", "alert": None}


def load_cases(path: Path = CASES_PATH) -> list[dict[str, Any]]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    return [{**case, **assess(case)} for case in cases]


def validate_cases(cases: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()

    for case in cases:
        case_id = case.get("id", "<missing>")
        if case_id in seen_ids:
            errors.append(f"{case_id}: duplicate case id")
        seen_ids.add(case_id)

        evidence = case.get("evidence", [])
        evidence_ids = {source.get("id") for source in evidence}
        for source in evidence:
            if source.get("stance") not in STANCES:
                errors.append(f"{case_id}: evidence {source.get('id')!r} has no valid stance")
        for index, assertion in enumerate(case.get("reasoning", []), start=1):
            citations = assertion.get("cites", [])
            if not citations:
                errors.append(f"{case_id}: assertion {index} has no citation")
            for citation in citations:
                cited_id = citation.split(" §", 1)[0]
                if cited_id not in evidence_ids:
                    errors.append(f"{case_id}: citation {citation!r} has no evidence object")

    return errors


def review_case(cases: list[dict[str, Any]], case_id: Any, action: Any) -> dict[str, str]:
    if not isinstance(case_id, str) or not case_id:
        raise BadRequest("caseId must be a non-empty string.")
    if action not in ALLOWED_ACTIONS:
        raise BadRequest(f"action must be one of {sorted(ALLOWED_ACTIONS)}.")

    case = next((item for item in cases if item.get("id") == case_id), None)
    if case is None:
        raise UnknownCase(f"Unknown synthetic case: {case_id!r}.")

    if action == "approve" and case["recommendationClass"] != "covered":
        raise ReviewRejected("Approval requires a complete, non-conflicting evidence state.")

    messages = {
        "approve": "Draft approved by the demo reviewer. No external write was performed.",
        "revision": "Revision requested. The draft would return to the controlled generation step.",
        "escalate": "Escalated to specialist review. The evidence trace remains attached.",
    }
    return {"caseId": case_id, "action": action, "message": messages[action]}


class DemoHandler(SimpleHTTPRequestHandler):
    cases: list[dict[str, Any]] = []

    def _send_json(self, payload: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler interface
        if self.path == "/api/health":
            self._send_json({"status": "ok", "caseCount": len(self.cases)})
            return
        if self.path == "/api/cases":
            self._send_json(self.cases)
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802 - stdlib handler interface
        if self.path != "/api/reviews":
            self._send_json({"error": "Not found."}, HTTPStatus.NOT_FOUND)
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= MAX_BODY_BYTES:
                raise BadRequest("Request body is missing or too large.")
            try:
                payload = json.loads(self.rfile.read(length))
            except (json.JSONDecodeError, UnicodeDecodeError) as error:
                raise BadRequest("Request body is not valid JSON.") from error
            if not isinstance(payload, dict):
                raise BadRequest("Request body must be a JSON object.")
            result = review_case(self.cases, payload.get("caseId"), payload.get("action"))
        except BadRequest as error:
            self._send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
        except UnknownCase as error:
            self._send_json({"error": str(error)}, HTTPStatus.NOT_FOUND)
        except ReviewRejected as error:
            self._send_json({"error": str(error)}, HTTPStatus.CONFLICT)
        else:
            self._send_json(result)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"{self.address_string()} - {format % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic decision-support demo.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=4173, type=int)
    args = parser.parse_args()

    cases = load_cases()
    errors = validate_cases(cases)
    if errors:
        raise SystemExit("Invalid synthetic case set:\n- " + "\n- ".join(errors))

    DemoHandler.cases = cases
    handler = partial(DemoHandler, directory=str(DEMO_DIR))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Synthetic demo running at http://{args.host}:{args.port}")
    print("No model, external service, or system of record is connected.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
