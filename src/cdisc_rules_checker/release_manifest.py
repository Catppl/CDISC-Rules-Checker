from __future__ import annotations

import hashlib
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

PATH_ARGUMENTS = frozenset(
    {"--core-root", "--core-python", "--runtime-requirements", "--rule-catalog"}
)


class ReleaseManifestError(ValueError):
    """Raised when the packaged standalone release cannot be trusted."""


@dataclass(frozen=True, slots=True)
class ReleaseManifest:
    path: Path
    payload: dict[str, object]
    resolved_arguments: tuple[str, ...]


def find_release_manifest() -> Path | None:
    candidates: list[Path] = []
    explicit = os.environ.get("CDISC_RULES_CHECKER_RELEASE_MANIFEST", "").strip()
    if explicit:
        candidates.append(Path(explicit))
    candidates.append(Path(sys.executable).resolve().parent / "release-manifest.json")
    candidates.append(Path(__file__).resolve().parents[2] / "release-manifest.json")
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    return None


def load_release_manifest(path: Path) -> ReleaseManifest:
    manifest_path = path.resolve()
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseManifestError(
            f"Unable to read {manifest_path.name}: {error}"
        ) from error
    if not isinstance(payload, dict):
        raise ReleaseManifestError("The release manifest must contain a JSON object.")
    _validate_identity(payload)
    arguments = payload.get("arguments")
    if not isinstance(arguments, list) or not all(
        isinstance(item, str) for item in arguments
    ):
        raise ReleaseManifestError("The release manifest arguments are invalid.")
    resolved_arguments = _resolve_arguments(manifest_path.parent, arguments)
    _validate_resource_hashes(manifest_path.parent, payload)
    return ReleaseManifest(manifest_path, payload, tuple(resolved_arguments))


def _validate_identity(payload: dict[str, object]) -> None:
    expected = {
        "component": "cdisc-rules-checker",
        "distribution": "standalone",
        "engine_version": "1.0.0",
        "target_platform": "windows-11-x64",
        "validation_available": True,
    }
    for key, value in expected.items():
        if payload.get(key) != value:
            raise ReleaseManifestError(f"Manifest field {key!r} is invalid.")


def _resolve_arguments(root: Path, arguments: list[str]) -> list[str]:
    resolved: list[str] = []
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        resolved.append(argument)
        if argument in PATH_ARGUMENTS:
            if index + 1 >= len(arguments):
                raise ReleaseManifestError(f"Missing value for {argument}.")
            raw_path = Path(arguments[index + 1])
            candidate = (
                raw_path.resolve()
                if raw_path.is_absolute()
                else (root / raw_path).resolve()
            )
            try:
                candidate.relative_to(root.resolve())
            except ValueError as error:
                raise ReleaseManifestError(
                    f"The argument {argument} escapes the package."
                ) from error
            resolved.append(str(candidate))
            index += 2
            continue
        index += 1
    return resolved


def _validate_resource_hashes(root: Path, payload: dict[str, object]) -> None:
    executable = _safe_manifest_path(root, payload.get("executable"), "executable")
    executable_hash = payload.get("executable_sha256")
    if (
        not isinstance(executable_hash, str)
        or _sha256_file(executable) != executable_hash
    ):
        raise ReleaseManifestError(
            "The packaged executable failed SHA-256 verification."
        )
    catalog = _safe_manifest_path(root, payload.get("rule_catalog"), "rule catalog")
    if not catalog.is_file():
        raise ReleaseManifestError("The packaged CORE rule catalog is missing.")
    rules = _safe_manifest_path(root, payload.get("rules_path"), "rules")
    rules_hash = payload.get("rules_sha256")
    if not isinstance(rules_hash, str) or _digest_tree(rules) != rules_hash:
        raise ReleaseManifestError(
            "The packaged CORE rules failed SHA-256 verification."
        )
    requirements_value = payload.get("runtime_requirements_path")
    requirements_hash = payload.get("runtime_requirements_sha256")
    if requirements_value is not None or requirements_hash is not None:
        requirements = _safe_manifest_path(
            root, requirements_value, "runtime requirements"
        )
        if (
            not isinstance(requirements_hash, str)
            or _sha256_file(requirements) != requirements_hash
        ):
            raise ReleaseManifestError(
                "The packaged runtime requirements failed SHA-256 verification."
            )


def _safe_manifest_path(root: Path, value: object, description: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ReleaseManifestError(f"The manifest {description} path is missing.")
    candidate = (root / value).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise ReleaseManifestError(
            f"The manifest {description} path escapes the package."
        ) from error
    if not candidate.exists():
        raise ReleaseManifestError(f"The packaged {description} is missing.")
    return candidate


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def _digest_tree(path: Path) -> str:
    if path.is_file():
        return _sha256_file(path)
    if not path.is_dir():
        raise ReleaseManifestError("The packaged rules path is invalid.")
    digest = hashlib.sha256()
    files = sorted(item for item in path.rglob("*") if item.is_file())
    if not files:
        raise ReleaseManifestError("The packaged rules directory is empty.")
    for item in files:
        relative = item.relative_to(path).as_posix().encode("utf-8")
        digest.update(len(relative).to_bytes(8, "big"))
        digest.update(relative)
        digest.update(bytes.fromhex(_sha256_file(item)))
    return digest.hexdigest()
