"""Application-callable G1 NDJSON client for the isolated G2 worker.

This is a diagnostic adapter only. It does not promote candidate tolerances,
supply vendor evidence, or claim production readiness. The desktop application
may integrate it only after the APP-01 application branch is independently
repaired/reviewed and the G2 production gates are satisfied.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Any, Mapping, Sequence
from uuid import uuid4

from fabrication_binding import make_request_envelope
from job_lifecycle import EngineJobLifecycle, JobLifecycleError

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_WORKER = ROOT / "research" / "g2_chatgpt" / "native_boundary_runtime.py"
HEX64 = re.compile(r"^[a-fA-F0-9]{64}$")


class G2WorkerTransportError(RuntimeError):
    """A local G2 worker process failed transport or lifecycle validation."""

    def __init__(self, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.code = code
        self.details = details or {}


@dataclass(frozen=True)
class WorkerRun:
    request_id: str
    operation: str
    request_sha256: str
    job_id: str
    accepted: dict
    events: tuple[dict, ...]
    terminal: dict
    returncode: int
    elapsed_seconds: float
    stderr: str

    @property
    def status(self) -> str:
        return str(self.terminal["status"])

    @property
    def completed(self) -> bool:
        return self.status == "completed"


def _tail(value: str | bytes | None, limit: int = 4000) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    return value[-limit:]


class G2WorkerProcessAdapter:
    """Spawn one isolated G2 worker for one immutable G1 request.

    The worker speaks one-request-per-process NDJSON. Events are retained in
    last_run for the application to display after the process exits. The
    current worker emits its event list after request handling; this adapter
    does not claim live progress streaming or cancellation support.
    """

    adapter_id = "NSS-G2-WORKER-PROCESS/0.1"
    verification = "DIAGNOSTIC ONLY — PRODUCTION NOT VERIFIED"

    def __init__(
        self,
        *,
        python_executable: str | None = None,
        worker_path: str | Path | None = None,
        repo_root: str | Path | None = None,
        command: Sequence[str] | None = None,
        timeout_seconds: float = 105.0,
        environment: Mapping[str, str] | None = None,
        asset_root: str | Path | None = None,
        asset_manifest_sha256: str | None = None,
        max_output_bytes: int = 32 * 1024 * 1024,
    ) -> None:
        if not isinstance(timeout_seconds, (int, float)) or isinstance(timeout_seconds, bool) or timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if not isinstance(max_output_bytes, int) or isinstance(max_output_bytes, bool) or max_output_bytes <= 0:
            raise ValueError("max_output_bytes must be a positive integer")

        self.repo_root = Path(repo_root or ROOT).resolve()
        self.worker_path = Path(worker_path or DEFAULT_WORKER).resolve()
        self.python_executable = python_executable or sys.executable
        self.timeout_seconds = float(timeout_seconds)
        self.max_output_bytes = max_output_bytes
        self.command = tuple(command) if command is not None else (
            self.python_executable,
            str(self.worker_path),
        )
        if not self.command or any(not isinstance(part, str) or not part for part in self.command):
            raise ValueError("command must contain non-empty strings")
        if command is None and not self.worker_path.is_file():
            raise G2WorkerTransportError(
                "WORKER_ENTRYPOINT_MISSING",
                "The configured G2 worker entrypoint does not exist.",
                {"worker_path": str(self.worker_path)},
            )

        self.environment = dict(os.environ if environment is None else environment)
        if asset_root is not None or asset_manifest_sha256 is not None:
            if asset_root is None or asset_manifest_sha256 is None:
                raise G2WorkerTransportError(
                    "ASSET_HOST_CONFIGURATION_INCOMPLETE",
                    "NSS_ASSET_ROOT and its trusted manifest SHA-256 pin must be configured together.",
                )
            self.environment["NSS_ASSET_ROOT"] = str(Path(asset_root))
            self.environment["NSS_ASSET_MANIFEST_SHA256"] = str(asset_manifest_sha256)

        configured_root = self.environment.get("NSS_ASSET_ROOT")
        configured_pin = self.environment.get("NSS_ASSET_MANIFEST_SHA256")
        if bool(configured_root) != bool(configured_pin):
            raise G2WorkerTransportError(
                "ASSET_HOST_CONFIGURATION_INCOMPLETE",
                "NSS_ASSET_ROOT and NSS_ASSET_MANIFEST_SHA256 must be configured together.",
            )
        if configured_pin and not HEX64.fullmatch(configured_pin):
            raise G2WorkerTransportError(
                "ASSET_HOST_MANIFEST_PIN_INVALID",
                "The host-pinned asset manifest digest must be 64 hexadecimal characters.",
            )

        self.last_run: WorkerRun | None = None

    def run_request(self, request: dict) -> WorkerRun:
        """Run a single G1 request and validate every returned lifecycle message."""
        try:
            lifecycle = EngineJobLifecycle(request)
        except (JobLifecycleError, TypeError, KeyError) as exc:
            raise G2WorkerTransportError(
                "INVALID_G1_REQUEST",
                f"Request failed local G1 envelope/JCS validation: {exc}",
                {"worker_invoked": False},
            ) from exc

        try:
            wire = json.dumps(
                request,
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            ) + "\n"
        except (TypeError, ValueError) as exc:
            raise G2WorkerTransportError(
                "REQUEST_NOT_JSON_SERIALIZABLE",
                f"G1 request cannot be serialized as strict JSON: {exc}",
                {"worker_invoked": False},
            ) from exc

        started = time.monotonic()
        try:
            completed = subprocess.run(
                list(self.command),
                cwd=str(self.repo_root),
                env=self.environment,
                input=wire,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise G2WorkerTransportError(
                "WORKER_TIMEOUT",
                f"G2 worker exceeded the {self.timeout_seconds:g}s process deadline; execution outcome is unknown.",
                {
                    "worker_invoked": True,
                    "execution_outcome": "unknown",
                    "timeout_seconds": self.timeout_seconds,
                    "stdout_tail": _tail(exc.stdout),
                    "stderr_tail": _tail(exc.stderr),
                },
            ) from exc
        except OSError as exc:
            raise G2WorkerTransportError(
                "WORKER_START_FAILED",
                f"G2 worker process could not be started: {exc}",
                {"worker_invoked": False},
            ) from exc

        elapsed = time.monotonic() - started
        stdout = completed.stdout or ""
        stderr = completed.stderr or ""
        if len(stdout.encode("utf-8")) > self.max_output_bytes:
            raise G2WorkerTransportError(
                "WORKER_OUTPUT_LIMIT_EXCEEDED",
                "G2 worker stdout exceeded the configured protocol output limit.",
                {"returncode": completed.returncode, "max_output_bytes": self.max_output_bytes},
            )
        if completed.returncode != 0:
            raise G2WorkerTransportError(
                "WORKER_EXIT_NONZERO",
                f"G2 worker exited with status {completed.returncode}.",
                {
                    "returncode": completed.returncode,
                    "stdout_tail": _tail(stdout),
                    "stderr_tail": _tail(stderr),
                },
            )

        lines = [line for line in stdout.splitlines() if line.strip()]
        if not lines:
            raise G2WorkerTransportError(
                "WORKER_NO_PROTOCOL_OUTPUT",
                "G2 worker exited without a G1 accepted/event/terminal message sequence.",
                {"returncode": completed.returncode, "stderr_tail": _tail(stderr)},
            )

        messages: list[dict] = []
        for index, line in enumerate(lines):
            try:
                message = json.loads(line)
            except json.JSONDecodeError as exc:
                raise G2WorkerTransportError(
                    "WORKER_OUTPUT_INVALID_JSON",
                    f"G2 worker stdout line {index + 1} is not a JSON protocol message.",
                    {"line": index + 1, "text_tail": _tail(line, 1000), "stderr_tail": _tail(stderr)},
                ) from exc
            if not isinstance(message, dict) or "worker_error" in message:
                raise G2WorkerTransportError(
                    "WORKER_OUTPUT_INVALID_MESSAGE",
                    f"G2 worker stdout line {index + 1} is not a G1 protocol object.",
                    {"line": index + 1, "message": message, "stderr_tail": _tail(stderr)},
                )
            messages.append(message)

        if len(messages) < 3:
            raise G2WorkerTransportError(
                "WORKER_LIFECYCLE_INCOMPLETE",
                "G2 worker must return accepted, at least one event, and exactly one terminal.",
                {"message_count": len(messages), "stderr_tail": _tail(stderr)},
            )

        try:
            accepted = messages[0]
            lifecycle.accept(accepted)
            events = tuple(messages[1:-1])
            for event in events:
                if "event" not in event:
                    raise JobLifecycleError("non-event message appeared before the terminal")
                lifecycle.record_event(event)

            terminal = messages[-1]
            if terminal.get("status") == "completed":
                lifecycle.complete(terminal)
            elif terminal.get("status") in ("failed", "cancelled"):
                lifecycle.fail(terminal)
            else:
                raise JobLifecycleError("last worker message is not a completed/failed/cancelled terminal")

            started_events = [event for event in events if event.get("event") == "job.started"]
            if len(started_events) != 1 or events[0].get("event") != "job.started":
                raise JobLifecycleError("worker must emit exactly one job.started event as its first event")
        except (JobLifecycleError, TypeError, KeyError) as exc:
            raise G2WorkerTransportError(
                "WORKER_LIFECYCLE_INVALID",
                f"G2 worker lifecycle failed G1 correlation/order validation: {exc}",
                {
                    "message_count": len(messages),
                    "stdout_tail": _tail(stdout),
                    "stderr_tail": _tail(stderr),
                },
            ) from exc

        run = WorkerRun(
            request_id=request["request_id"],
            operation=request["operation"],
            request_sha256=request["request_sha256"],
            job_id=lifecycle.job_id or "",
            accepted=accepted,
            events=events,
            terminal=terminal,
            returncode=completed.returncode,
            elapsed_seconds=elapsed,
            stderr=stderr,
        )
        self.last_run = run
        return run

    def capabilities(self) -> dict:
        """Return the real worker capability payload; never the app's mock list."""
        request = make_request_envelope(
            "capabilities",
            {
                "schema_version": "1.0",
                "client": {
                    "name": "Natural Stone Studio desktop",
                    "version": self.adapter_id,
                    "build_sha": None,
                },
                "supported_protocol_versions": ["1.0"],
                "required_operations": ["capabilities"],
            },
            str(uuid4()),
        )
        run = self.run_request(request)
        if run.terminal["status"] != "completed":
            return run.terminal
        return run.terminal["payload"]

    def generate(self, request: dict) -> dict:
        if request.get("operation") != "generate":
            raise G2WorkerTransportError(
                "OPERATION_MISMATCH",
                "generate() accepts only a G1 operation=generate envelope.",
                {"worker_invoked": False},
            )
        return self.run_request(request).terminal

    def validate_boundary(self, request: dict) -> dict:
        if request.get("operation") != "validate_boundary":
            raise G2WorkerTransportError(
                "OPERATION_MISMATCH",
                "validate_boundary() accepts only a G1 operation=validate_boundary envelope.",
                {"worker_invoked": False},
            )
        return self.run_request(request).terminal

    def state_label(self) -> str:
        return f"{self.adapter_id} / {self.verification}"
