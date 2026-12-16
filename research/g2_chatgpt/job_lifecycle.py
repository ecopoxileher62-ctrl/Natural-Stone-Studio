"""G2-06 receiver-side validation for G1 asynchronous engine job messages.

This is a transport-contract guard, not a geometry engine or worker runtime.
It validates immutable request correlation, accepted-job identity, event
ordering, exactly-one terminal semantics, and the separate cancel control flow.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

import rfc8785
from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = ROOT / "architecture" / "G1" / "schemas"
REQUEST_SCHEMA = json.loads((SCHEMAS / "engine-request-envelope.schema.json").read_text(encoding="utf-8"))
ACCEPTED_SCHEMA = json.loads((SCHEMAS / "engine-job-accepted.schema.json").read_text(encoding="utf-8"))
EVENT_SCHEMA = json.loads((SCHEMAS / "engine-job-event.schema.json").read_text(encoding="utf-8"))
RESULT_SCHEMA = json.loads((SCHEMAS / "engine-result-envelope.schema.json").read_text(encoding="utf-8"))
ERROR_SCHEMA = json.loads((SCHEMAS / "engine-error-envelope.schema.json").read_text(encoding="utf-8"))
OPERATION_SCHEMA = json.loads((SCHEMAS / "operation-payloads.schema.json").read_text(encoding="utf-8"))


class JobLifecycleError(ValueError):
    """A transport message is invalid, uncorrelated, or violates job lifecycle."""


def _validate(schema: dict, value: dict, label: str) -> None:
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value),
        key=lambda error: (list(map(str, error.absolute_path)), error.message),
    )
    if errors:
        details = []
        for error in errors[:8]:
            path = "/".join(map(str, error.absolute_path)) or "$"
            details.append(f"{path}: {error.message}")
        raise JobLifecycleError(f"{label} schema invalid: " + "; ".join(details))


def _request_digest(request: dict) -> str:
    unsigned = {key: value for key, value in request.items() if key != "request_sha256"}
    try:
        return sha256(rfc8785.dumps(unsigned)).hexdigest()
    except Exception as exc:
        raise JobLifecycleError(f"RFC 8785 request canonicalization failed: {exc}") from exc


def _validate_operation_payload(operation: str, direction: str, payload: dict) -> None:
    key = operation + ("Request" if direction == "request" else "Result")
    definition = OPERATION_SCHEMA["$defs"].get(key)
    if definition is None:
        raise JobLifecycleError(f"missing G1 operation schema: {key}")
    schema = {
        "$schema": OPERATION_SCHEMA["$schema"],
        "$defs": OPERATION_SCHEMA["$defs"],
        **definition,
    }
    _validate(schema, payload, f"{operation} {direction} payload")


class EngineJobLifecycle:
    """Validate one registered asynchronous request through exactly one terminal."""

    def __init__(self, request: dict):
        _validate(REQUEST_SCHEMA, request, "engine request")
        digest = _request_digest(request)
        if request["request_sha256"].lower() != digest:
            raise JobLifecycleError("registered request_sha256 does not match RFC 8785 request bytes")
        self.request = deepcopy(request)
        self.request_sha256 = digest
        self.job_id: str | None = None
        self.state = "registered"
        self.events: list[dict] = []
        self.terminal: dict | None = None
        self._started_seen = False
        self._control_request_ids: set[str] = set()

    def _check_binding(self, message: dict, expected: dict, *, asynchronous: bool) -> None:
        for key in ("protocol_version", "request_id", "operation", "request_sha256"):
            if message.get(key) != expected[key]:
                raise JobLifecycleError(f"transport binding mismatch: {key}")
        if asynchronous and message.get("job_id") != self.job_id:
            raise JobLifecycleError("asynchronous job_id mismatch")

    def accept(self, accepted: dict) -> dict:
        if self.job_id is not None or self.state != "registered":
            raise JobLifecycleError("duplicate or out-of-order job acceptance")
        _validate(ACCEPTED_SCHEMA, accepted, "job accepted")
        self._check_binding(accepted, self.request, asynchronous=False)
        self.job_id = accepted["job_id"]
        self.state = "queued"
        return {"job_id": self.job_id, "state": self.state, "request_sha256": self.request_sha256}

    def record_event(self, event: dict) -> dict:
        if self.job_id is None:
            raise JobLifecycleError("job event arrived before acceptance")
        if self.terminal is not None:
            raise JobLifecycleError("job event arrived after terminal message")
        _validate(EVENT_SCHEMA, event, "job event")
        self._check_binding(event, self.request, asynchronous=True)
        if event["event"] == "job.started":
            if self._started_seen:
                raise JobLifecycleError("duplicate job.started event")
            self._started_seen = True
            self.state = "running"
        elif self.state == "queued":
            # Non-start events are allowed by G1; they establish that execution
            # has begun without inventing a required job.started message.
            self.state = "running"
        self.events.append(deepcopy(event))
        return {"job_id": self.job_id, "state": self.state, "event_count": len(self.events)}

    def complete(self, result: dict) -> dict:
        return self._finish(result, RESULT_SCHEMA, "completed")

    def fail(self, error: dict) -> dict:
        status = error.get("status")
        if status not in ("failed", "cancelled"):
            raise JobLifecycleError("error terminal status must be failed or cancelled")
        return self._finish(error, ERROR_SCHEMA, status)

    def _finish(self, terminal: dict, schema: dict, status: str) -> dict:
        if self.job_id is None:
            raise JobLifecycleError("terminal message arrived before job acceptance")
        if self.terminal is not None:
            raise JobLifecycleError("duplicate terminal message")
        _validate(schema, terminal, f"{status} terminal")
        self._check_binding(terminal, self.request, asynchronous=True)
        if status == "completed" and terminal.get("status") != "completed":
            raise JobLifecycleError("completed terminal status mismatch")
        if status in ("failed", "cancelled") and terminal.get("status") != status:
            raise JobLifecycleError("error terminal status mismatch")
        self.terminal = deepcopy(terminal)
        self.state = status
        return {"job_id": self.job_id, "state": self.state, "event_count": len(self.events)}

    def acknowledge_cancel(self, cancel_request: dict, cancel_result: dict) -> dict:
        """Validate a separate cancel request/ack without terminating the original job."""
        if self.job_id is None:
            raise JobLifecycleError("cannot cancel a job that was not accepted")
        _validate(REQUEST_SCHEMA, cancel_request, "cancel request envelope")
        if cancel_request["operation"] != "cancel":
            raise JobLifecycleError("cancel control request must use operation=cancel")
        if cancel_request["request_id"] == self.request["request_id"]:
            raise JobLifecycleError("cancel request must have its own request_id")
        if cancel_request["request_id"] in self._control_request_ids:
            raise JobLifecycleError("duplicate cancel control request_id")
        if _request_digest(cancel_request) != cancel_request["request_sha256"].lower():
            raise JobLifecycleError("cancel request digest mismatch")
        _validate_operation_payload("cancel", "request", cancel_request["payload"])
        if cancel_request["payload"]["job_id"] != self.job_id:
            raise JobLifecycleError("cancel request targets a different job_id")

        _validate(RESULT_SCHEMA, cancel_result, "cancel result envelope")
        self._check_binding(cancel_result, cancel_request, asynchronous=False)
        if "job_id" in cancel_result:
            raise JobLifecycleError("cancel control result must not masquerade as the original asynchronous terminal")
        _validate_operation_payload("cancel", "result", cancel_result["payload"])
        payload = cancel_result["payload"]
        if payload["job_id"] != self.job_id:
            raise JobLifecycleError("cancel result acknowledges a different target job_id")

        if payload["state"] == "cancellation_requested":
            if not payload["accepted"] or self.terminal is not None:
                raise JobLifecycleError("cancellation_requested must be accepted before the original terminal")
        elif payload["state"] == "already_completed":
            if payload["accepted"] or self.state != "completed":
                raise JobLifecycleError("already_completed cancel result conflicts with original job state")
        elif payload["state"] == "already_cancelled":
            if payload["accepted"] or self.state != "cancelled":
                raise JobLifecycleError("already_cancelled cancel result conflicts with original job state")
        elif payload["state"] == "not_cancellable" and payload["accepted"]:
            raise JobLifecycleError("not_cancellable result cannot be accepted")

        self._control_request_ids.add(cancel_request["request_id"])
        return {
            "cancel_request_id": cancel_request["request_id"],
            "target_job_id": self.job_id,
            "cancel_state": payload["state"],
            "original_job_state": self.state,
            "original_terminal_received": self.terminal is not None,
        }
