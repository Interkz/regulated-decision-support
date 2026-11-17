"""Zero-dependency local API for the synthetic decision-support demo."""

from __future__ import annotations

import argparse
import json
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
DEMO_DIR = ROOT / "demo"
CASES_PATH = DEMO_DIR / "cases.json"
ALLOWED_ACTIONS = {"approve", "revision", "escalate"}


class ReviewRejected(ValueError):
    """Raised when a requested review action crosses the human-control boundary."""


def load_cases() -> list[dict[str, Any]]:
    return json.loads(CASES_PATH.read_text(encoding="utf-8"))


def validate_cases(cases: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()

    for case in cases:
        case_id = case.get("id", "<missing>")
        if case_id in seen_ids:
            errors.append(f"{case_id}: duplicate case id")
        seen_ids.add(case_id)

        evidence_ids = {source.get("id") for source in case.get("evidence", [])}
        for index, assertion in enumerate(case.get("reasoning", []), start=1):
            citations = assertion.get("cites", [])
            if not citations:
                errors.append(f"{case_id}: assertion {index} has no citation")
            for citation in citations:
                cited_id = citation.split(" §", 1)[0]
                if cited_id not in evidence_ids:
                    errors.append(f"{case_id}: citation {citation!r} has no evidence object")

        recommendation_class = case.get("recommendationClass")
        if recommendation_class in {"mixed", "insufficient"} and not case.get("alert"):
            errors.append(f"{case_id}: blocked state has no visible alert")

    return errors


def review_case(cases: list[dict[str, Any]], case_id: str, action: str) -> dict[str, str]:
    if action not in ALLOWED_ACTIONS:
        raise ReviewRejected(f"Unsupported review action: {action!r}.")

    case = next((item for item in cases if item.get("id") == case_id), None)
    if case is None:
        raise ReviewRejected(f"Unknown synthetic case: {case_id!r}.")

    if action == "approve" and case.get("recommendationClass") != "covered":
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
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 10_000:
                raise ReviewRejected("Request body is missing or too large.")
            payload = json.loads(self.rfile.read(length))
            result = review_case(self.cases, payload.get("caseId", ""), payload.get("action", ""))
        except (json.JSONDecodeError, ReviewRejected) as error:
            self._send_json({"error": str(error)}, HTTPStatus.CONFLICT)
            return

        self._send_json(result, HTTPStatus.CREATED)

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
