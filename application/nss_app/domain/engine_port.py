"""Frozen G1 Engine Port v1.0 adapter surface.

Only envelopes, digest binding and a clearly labelled mock are implemented.
No geometry, style learning or QA result is produced here. Real engine
integration is Codex G2/G3 work and remains NOT VERIFIED.
"""
from __future__ import annotations

from typing import Any, Dict, Optional
from uuid import uuid4

from .canon import CANONICALIZATION_ID, sha256_json

PROTOCOL_VERSION = "1.0"
SUPPORTED_OPERATIONS = (
    "capabilities",
    "analyze_reference",
    "validate_boundary",
    "generate",
    "edit",
    "validate_design",
    "validate_fabrication",
    "evaluate_piece_fit",
    "evaluate_3d_cut",
    "nest_batch",
    "replay",
    "cancel",
)


class EnvelopeError(ValueError):
    pass


def build_request(operation: str, payload: Dict[str, Any], request_id: Optional[str] = None) -> Dict[str, Any]:
    if operation not in SUPPORTED_OPERATIONS:
        raise EnvelopeError(f"unsupported operation: {operation}")
    envelope: Dict[str, Any] = {
        "protocol_version": PROTOCOL_VERSION,
        "request_id": request_id or str(uuid4()),
        "operation": operation,
        "payload": payload,
    }
    envelope["request_sha256"] = sha256_json(envelope)
    return envelope


def verify_request(envelope: Dict[str, Any]) -> bool:
    try:
        digest = envelope["request_sha256"]
        body = {k: v for k, v in envelope.items() if k != "request_sha256"}
        return isinstance(digest, str) and sha256_json(body) == digest
    except Exception:
        return False


class MockEngineAdapter:
    """Non-production adapter. It never returns geometry or QA PASS."""

    adapter_id = "MOCK-APP-01-NONPRODUCTION"
    verification = "NOT VERIFIED"
    note = "明确标记的模拟适配器：不产出真实铺装几何、风格分析或生产验收结果。"

    def capabilities(self) -> Dict[str, Any]:
        response = {
            "protocol_version": PROTOCOL_VERSION,
            "status": "completed",
            "result": {
                "supported_operations": list(SUPPORTED_OPERATIONS),
                "schema_versions": {"engine": PROTOCOL_VERSION, "geometry": "1.0"},
                "feature_flags": {"mock": True, "production_engine_available": False},
                "engine_version": self.adapter_id,
                "build_sha": "MOCK-NO-BUILD",
                "canonicalization": CANONICALIZATION_ID,
                "verification": self.verification,
                "note": self.note,
            },
        }
        return response

    def generate(self, request: Dict[str, Any]) -> Dict[str, Any]:
        if not verify_request(request):
            raise EnvelopeError("request digest mismatch")
        return {
            "protocol_version": PROTOCOL_VERSION,
            "request_id": request["request_id"],
            "operation": "generate",
            "request_sha256": request["request_sha256"],
            "status": "failed",
            "error": {
                "code": "ENGINE_NOT_AVAILABLE_MOCK",
                "severity": "blocking",
                "message": "真实生成引擎尚未交付；模拟适配器不会生成铺装效果或生产结果。",
                "verification": self.verification,
            },
            "gate_states": {"design": "NOT VERIFIED", "fabrication": "NOT VERIFIED", "delivery": "NOT VERIFIED"},
        }

    def state_label(self) -> str:
        return f"{self.adapter_id} / {self.verification}"
