"""Deterministic JSON canonicalization and SHA-256 helpers.

RFC 8785 JCS is used when the optional ``rfc8785`` dependency is installed.
The fallback is deterministic within this application and is explicitly
labelled so it cannot be confused with a cross-language JCS digest.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any

try:  # pragma: no cover - depends on environment
    import rfc8785  # type: ignore

    _HAS_JCS = True
except Exception:  # pragma: no cover
    rfc8785 = None  # type: ignore
    _HAS_JCS = False


CANONICALIZATION_ID = "RFC8785-JCS" if _HAS_JCS else "LOCAL-DETERMINISTIC-JSON-v1"


class CanonError(ValueError):
    pass


def canonical_bytes(value: Any) -> bytes:
    if _HAS_JCS:
        try:
            return rfc8785.dumps(value)  # type: ignore[return-value]
        except Exception as exc:  # pragma: no cover
            raise CanonError(f"JCS serialization failed: {exc}") from exc

    def norm(item: Any) -> Any:
        if isinstance(item, dict):
            return {str(k): norm(item[k]) for k in sorted(item, key=str)}
        if isinstance(item, (list, tuple)):
            return [norm(v) for v in item]
        if isinstance(item, float):
            if not math.isfinite(item):
                raise CanonError("non-finite float is not serializable")
            return item
        if isinstance(item, (str, int, bool)) or item is None:
            return item
        raise CanonError(f"unsupported JSON value: {type(item).__name__}")

    return json.dumps(norm(value), ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_json(value: Any) -> str:
    return sha256_bytes(canonical_bytes(value))
