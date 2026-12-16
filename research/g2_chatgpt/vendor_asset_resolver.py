"""Manifest-pinned, offline resolver for immutable NSS managed assets.

This component resolves only explicit nss-asset URIs from a manifest whose
SHA-256 is pinned by trusted host configuration. It never fetches network
resources or accepts arbitrary filesystem paths. A verified digest proves
byte identity, not the supplier's authenticity or the correctness of its data.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
from urllib.parse import urlsplit


HEX64 = re.compile(r"^[a-fA-F0-9]{64}$")
MANIFEST_MAX_BYTES = 2 * 1024 * 1024


class AssetResolutionError(ValueError):
    """A managed asset URI cannot be resolved under the pinned asset manifest."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ResolvedAsset:
    uri: str
    sha256: str
    size_bytes: int
    media_type: str
    asset_kind: str
    relative_path: str
    content: bytes = field(repr=False)


def _safe_relative_path(value: str) -> tuple[str, ...]:
    if (
        not isinstance(value, str)
        or not value
        or "\\" in value
        or "\x00" in value
        or value.startswith("/")
        or re.match(r"^[A-Za-z]:", value)
    ):
        raise AssetResolutionError("UNSAFE_ASSET_PATH", "asset manifest path must be a canonical relative POSIX path")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or not path.parts
        or any(part in ("", ".", "..") for part in path.parts)
        or path.as_posix() != value
    ):
        raise AssetResolutionError("UNSAFE_ASSET_PATH", "asset manifest path contains traversal or non-canonical segments")
    return path.parts


def _validate_uri(uri: str) -> str:
    if (
        not isinstance(uri, str)
        or not uri
        or len(uri) > 2048
        or "\\" in uri
        or "%" in uri
        or any(ord(char) < 0x20 for char in uri)
    ):
        raise AssetResolutionError("INVALID_ASSET_URI", "asset URI is empty, oversized or non-canonical")
    try:
        parsed = urlsplit(uri)
        port = parsed.port
    except ValueError as exc:
        raise AssetResolutionError("INVALID_ASSET_URI", "asset URI authority is invalid") from exc
    if (
        parsed.scheme != "nss-asset"
        or not parsed.netloc
        or parsed.username is not None
        or parsed.password is not None
        or port is not None
        or parsed.query
        or parsed.fragment
        or not parsed.path.startswith("/")
        or parsed.netloc != parsed.netloc.lower()
    ):
        raise AssetResolutionError("INVALID_ASSET_URI", "only canonical nss-asset URIs without credentials, ports, query or fragment are allowed")
    segments = parsed.path.split("/")[1:]
    if not segments or any(segment in ("", ".", "..") for segment in segments):
        raise AssetResolutionError("INVALID_ASSET_URI", "asset URI path contains empty or traversal segments")
    if uri != f"nss-asset://{parsed.netloc}{parsed.path}":
        raise AssetResolutionError("INVALID_ASSET_URI", "asset URI is not in canonical form")
    return uri


def _reject_duplicate_json_keys(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise AssetResolutionError("DUPLICATE_MANIFEST_KEY", f"duplicate JSON object key: {key}")
        result[key] = value
    return result


class NSSAssetResolver:
    """Resolve immutable local assets from a manifest pinned by SHA-256.

    The expected manifest digest must come from trusted host configuration,
    not from the request being evaluated.
    """

    def __init__(
        self,
        root_dir: str | Path,
        *,
        expected_manifest_sha256: str,
        manifest_relative_path: str = "asset-manifest.json",
        max_asset_bytes: int = 50 * 1024 * 1024,
    ):
        if not isinstance(expected_manifest_sha256, str) or not HEX64.fullmatch(expected_manifest_sha256):
            raise AssetResolutionError("INVALID_MANIFEST_SHA", "a trusted 64-hex manifest SHA-256 pin is required")
        if not isinstance(max_asset_bytes, int) or isinstance(max_asset_bytes, bool) or max_asset_bytes <= 0:
            raise AssetResolutionError("INVALID_ASSET_SIZE_LIMIT", "max_asset_bytes must be a positive integer")

        root_input = Path(root_dir)
        if root_input.is_symlink():
            raise AssetResolutionError("UNSAFE_ASSET_ROOT", "managed asset root must not be a symlink")
        try:
            root = root_input.resolve(strict=True)
        except OSError as exc:
            raise AssetResolutionError("ASSET_ROOT_UNAVAILABLE", "managed asset root is unavailable") from exc
        if not root.is_dir():
            raise AssetResolutionError("INVALID_ASSET_ROOT", "managed asset root must be a directory")

        self.root = root
        self.max_asset_bytes = max_asset_bytes
        manifest_parts = _safe_relative_path(manifest_relative_path)
        manifest_bytes = self._read_relative_file(manifest_parts, MANIFEST_MAX_BYTES)
        actual_manifest_sha = sha256(manifest_bytes).hexdigest()
        if actual_manifest_sha.lower() != expected_manifest_sha256.lower():
            raise AssetResolutionError("MANIFEST_HASH_MISMATCH", "asset manifest bytes do not match the trusted SHA-256 pin")
        self.manifest_sha256 = actual_manifest_sha

        try:
            manifest = json.loads(
                manifest_bytes.decode("utf-8"),
                object_pairs_hook=_reject_duplicate_json_keys,
            )
        except AssetResolutionError:
            raise
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AssetResolutionError("INVALID_ASSET_MANIFEST", "asset manifest is not valid UTF-8 JSON") from exc

        if not isinstance(manifest, dict) or set(manifest) != {"schema_version", "assets"}:
            raise AssetResolutionError("INVALID_ASSET_MANIFEST", "asset manifest must contain only schema_version and assets")
        if manifest.get("schema_version") != "1.0" or not isinstance(manifest.get("assets"), list):
            raise AssetResolutionError("INVALID_ASSET_MANIFEST", "unsupported asset manifest schema or assets list")

        entries: dict[str, dict] = {}
        paths: set[str] = set()
        for index, entry in enumerate(manifest["assets"]):
            if not isinstance(entry, dict) or set(entry) != {
                "uri", "relative_path", "sha256", "media_type", "asset_kind"
            }:
                raise AssetResolutionError("INVALID_ASSET_MANIFEST", f"asset entry {index} has an invalid field set")
            uri = _validate_uri(entry["uri"])
            parts = _safe_relative_path(entry["relative_path"])
            digest = entry["sha256"]
            if not isinstance(digest, str) or not HEX64.fullmatch(digest):
                raise AssetResolutionError("INVALID_ASSET_MANIFEST", f"asset entry {index} has an invalid SHA-256")
            if not isinstance(entry["media_type"], str) or not entry["media_type"].strip():
                raise AssetResolutionError("INVALID_ASSET_MANIFEST", f"asset entry {index} has no media type")
            if not isinstance(entry["asset_kind"], str) or not entry["asset_kind"].strip():
                raise AssetResolutionError("INVALID_ASSET_MANIFEST", f"asset entry {index} has no asset kind")
            relative_path = PurePosixPath(*parts).as_posix()
            if uri in entries:
                raise AssetResolutionError("DUPLICATE_ASSET_URI", f"asset URI is registered more than once: {uri}")
            if relative_path in paths:
                raise AssetResolutionError("DUPLICATE_ASSET_PATH", f"asset path is registered more than once: {relative_path}")
            paths.add(relative_path)
            entries[uri] = {
                "relative_path": relative_path,
                "sha256": digest.lower(),
                "media_type": entry["media_type"],
                "asset_kind": entry["asset_kind"],
            }
        self._entries = entries

    def _read_relative_file(self, parts: tuple[str, ...], max_bytes: int) -> bytes:
        current = self.root
        try:
            for part in parts:
                current = current / part
                metadata = current.lstat()
                if stat.S_ISLNK(metadata.st_mode):
                    raise AssetResolutionError("SYMLINK_ASSET_PATH", "managed asset paths must not contain symlinks")
            resolved = current.resolve(strict=True)
        except AssetResolutionError:
            raise
        except OSError as exc:
            raise AssetResolutionError("ASSET_FILE_UNAVAILABLE", "managed asset file is unavailable") from exc

        if not resolved.is_relative_to(self.root):
            raise AssetResolutionError("ASSET_PATH_ESCAPE", "managed asset path escapes the configured root")

        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        try:
            descriptor = os.open(str(resolved), flags)
        except OSError as exc:
            raise AssetResolutionError("ASSET_FILE_UNAVAILABLE", "managed asset file could not be opened safely") from exc
        with os.fdopen(descriptor, "rb") as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode):
                raise AssetResolutionError("ASSET_NOT_REGULAR_FILE", "managed asset must be a regular file")
            if opened.st_size <= 0:
                raise AssetResolutionError("EMPTY_ASSET", "managed asset file is empty")
            if opened.st_size > max_bytes:
                raise AssetResolutionError("ASSET_TOO_LARGE", "managed asset exceeds the configured byte limit")
            content = stream.read(max_bytes + 1)
            if len(content) > max_bytes:
                raise AssetResolutionError("ASSET_TOO_LARGE", "managed asset exceeds the configured byte limit")
            if len(content) != opened.st_size:
                raise AssetResolutionError("ASSET_CHANGED_DURING_READ", "managed asset changed while being read")
            return content

    def resolve_asset(
        self,
        uri: str,
        *,
        expected_sha256: str,
        expected_asset_kind: str | None = None,
    ) -> ResolvedAsset:
        canonical_uri = _validate_uri(uri)
        if not isinstance(expected_sha256, str) or not HEX64.fullmatch(expected_sha256):
            raise AssetResolutionError("INVALID_EXPECTED_ASSET_SHA", "a 64-hex expected asset SHA-256 is required")
        entry = self._entries.get(canonical_uri)
        if entry is None:
            raise AssetResolutionError("ASSET_URI_NOT_REGISTERED", "asset URI is not present in the pinned manifest")
        if entry["sha256"] != expected_sha256.lower():
            raise AssetResolutionError("EXPECTED_HASH_MISMATCH", "requested SHA-256 differs from the pinned manifest entry")
        if expected_asset_kind is not None and entry["asset_kind"] != expected_asset_kind:
            raise AssetResolutionError("ASSET_KIND_MISMATCH", "manifest asset kind does not match the requested evidence type")

        parts = _safe_relative_path(entry["relative_path"])
        content = self._read_relative_file(parts, self.max_asset_bytes)
        actual = sha256(content).hexdigest()
        if actual != entry["sha256"] or actual != expected_sha256.lower():
            raise AssetResolutionError("ASSET_HASH_MISMATCH", "resolved asset bytes do not match the pinned SHA-256")
        return ResolvedAsset(
            uri=canonical_uri,
            sha256=actual,
            size_bytes=len(content),
            media_type=entry["media_type"],
            asset_kind=entry["asset_kind"],
            relative_path=entry["relative_path"],
            content=content,
        )

    def resolve_bytes(
        self,
        uri: str,
        *,
        expected_sha256: str,
        expected_asset_kind: str | None = None,
    ) -> bytes:
        return self.resolve_asset(
            uri,
            expected_sha256=expected_sha256,
            expected_asset_kind=expected_asset_kind,
        ).content

    def resolve_asset_by_sha256(
        self,
        expected_sha256: str,
        *,
        expected_asset_kind: str,
    ) -> ResolvedAsset:
        """Resolve one unique registered asset by exact digest and asset kind."""
        if not isinstance(expected_sha256, str) or not HEX64.fullmatch(expected_sha256):
            raise AssetResolutionError("INVALID_EXPECTED_ASSET_SHA", "a 64-hex expected asset SHA-256 is required")
        if not isinstance(expected_asset_kind, str) or not expected_asset_kind.strip():
            raise AssetResolutionError("INVALID_EXPECTED_ASSET_KIND", "expected asset kind is required")
        digest = expected_sha256.lower()
        matches = [
            uri for uri, entry in self._entries.items()
            if entry["sha256"] == digest and entry["asset_kind"] == expected_asset_kind
        ]
        if not matches:
            raise AssetResolutionError(
                "ASSET_SHA_NOT_REGISTERED",
                "no asset of the requested kind matches the exact SHA-256",
            )
        if len(matches) != 1:
            raise AssetResolutionError(
                "AMBIGUOUS_ASSET_SHA",
                "more than one managed asset URI has the requested SHA-256 and asset kind",
            )
        return self.resolve_asset(
            matches[0],
            expected_sha256=digest,
            expected_asset_kind=expected_asset_kind,
        )

    def resolve_bytes_by_sha256(
        self,
        expected_sha256: str,
        *,
        expected_asset_kind: str,
    ) -> bytes:
        return self.resolve_asset_by_sha256(
            expected_sha256,
            expected_asset_kind=expected_asset_kind,
        ).content
