"""Execute the atomic rules-evidence promotion contract in a supplied root."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=path.parent, prefix=f".{path.name}.", delete=False
    ) as stream:
        temporary = Path(stream.name)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def _relative(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def _resolve(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as error:
        raise ValueError(f"Promotion path escapes root: {relative}") from error
    return path


def _resolve_source(root: Path, manifest: dict[str, Any], source: str) -> Path:
    """Resolve a manifest source while keeping destinations root-confined.

    Staging may live outside the repository (for example under ``/tmp``), so
    an absolute source is allowed only when it is below the manifest's
    declared ``source_staging_path``.  Relative sources retain the compact
    repository-local form used by unit tests and in-repository staging.
    """

    raw = Path(source)
    if not raw.is_absolute():
        return _resolve(root, source)
    staging_value = str(manifest.get("source_staging_path") or "").strip()
    if not staging_value:
        raise ValueError(
            "Absolute promotion source requires source_staging_path."
        )
    staging_root = Path(staging_value).expanduser().resolve()
    resolved = raw.expanduser().resolve()
    try:
        resolved.relative_to(staging_root)
    except ValueError as error:
        raise ValueError(
            f"Promotion source escapes declared staging path: {source}"
        ) from error
    return resolved


class PromotionExecutor:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.pointer_path = self.root / "resources/rule-evidence/index.json"
        self.journal_path = self.root / "resources/rule-evidence/promotion-journal.json"

    def _load_pointer(self) -> dict[str, Any]:
        if not self.pointer_path.exists():
            return {}
        return json.loads(self.pointer_path.read_text(encoding="utf-8"))

    def _validate_pointer_artifacts(self, pointer: dict[str, Any]) -> None:
        """Verify the artifact set referenced by the commit authority.

        A pointer that already references the new revision is authoritative even
        if the process died before journaling ``COMMITTED``.  Recovery must
        therefore validate the referenced files before reconciling the journal;
        it must never roll back merely because the journal is behind.
        """

        if pointer.get("promotion_state") != "PROMOTED":
            raise ValueError("Current pointer is not a promoted artifact set.")
        artifacts = pointer.get("artifacts")
        if not isinstance(artifacts, dict) or not artifacts:
            raise ValueError("Current pointer has no promoted artifact set.")
        revision = str(pointer.get("active_revision") or "").strip()
        if not revision:
            raise ValueError("Current pointer is missing active_revision.")
        for role, record in artifacts.items():
            if not isinstance(record, dict):
                raise TypeError(f"Current pointer artifact is invalid: {role}")
            path = _resolve(self.root, str(record.get("path") or ""))
            expected = str(record.get("sha256") or "")
            if not path.is_file() or not expected or sha256(path) != expected:
                raise ValueError(
                    f"Current pointer artifact is missing or has wrong SHA: {role}"
                )

        for pointer_key in (
            "promotion_manifest_path",
            "promotion_result_path",
        ):
            path = _resolve(self.root, str(pointer.get(pointer_key) or ""))
            expected = str(pointer.get(pointer_key.replace("_path", "_sha256")) or "")
            if not path.is_file() or not expected or sha256(path) != expected:
                raise ValueError(
                    f"Current pointer control artifact is missing or has wrong SHA: {pointer_key}"
                )

    def _write_journal(self, journal: dict[str, Any]) -> None:
        atomic_write(self.journal_path, canonical(journal) + b"\n")

    def _validate_manifest(self, manifest: dict[str, Any], manifest_path: Path) -> str:
        if manifest.get("promotion_allowed") is False:
            gate = manifest.get("promotion_gate") or {}
            raise ValueError(
                "Promotion manifest is blocked by staging gates: "
                + "; ".join(str(item) for item in gate.get("blockers", []))
            )
        revision = str(manifest.get("rules_revision") or "").strip()
        if not revision:
            raise ValueError("Promotion manifest is missing rules_revision.")
        artifacts = manifest.get("artifacts")
        if not isinstance(artifacts, list) or not artifacts:
            raise ValueError("Promotion manifest must contain artifacts.")
        seen_roles: set[str] = set()
        for artifact in artifacts:
            if not isinstance(artifact, dict):
                raise TypeError("Promotion artifact entry must be an object.")
            role = str(artifact.get("role") or "")
            if not role or role in seen_roles:
                raise ValueError(
                    f"Promotion artifact role is missing or duplicated: {role}"
                )
            seen_roles.add(role)
            if role in {"promotion-manifest", "promotion-result"}:
                raise ValueError(
                    "Promotion control files must not be manifest artifacts."
                )
            if artifact.get("artifact_revision", revision) != revision:
                raise ValueError(f"Artifact revision mismatch for {role}.")
            source = _resolve_source(
                self.root, manifest, str(artifact.get("source") or "")
            )
            if not source.is_file():
                if artifact.get("required", True):
                    raise ValueError(f"Required promotion source is missing: {source}")
                continue
            expected = str(artifact.get("sha256") or "")
            if expected != sha256(source):
                raise ValueError(f"Promotion source SHA-256 mismatch for {role}.")
        pointer = manifest.get("current_pointer") or {}
        if (
            pointer.get("destination", "resources/rule-evidence/index.json")
            != "resources/rule-evidence/index.json"
        ):
            raise ValueError(
                "Promotion manifest current pointer must be resources/rule-evidence/index.json."
            )
        if manifest_path.name == "promotion-manifest.json" and any(
            artifact.get("role") == "promotion-manifest" for artifact in artifacts
        ):
            raise ValueError("Promotion manifest cannot hash itself as an artifact.")
        return revision

    def _copy_atomic(self, source: Path, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            dir=destination.parent, prefix=f".{destination.name}.", delete=False
        ) as stream:
            temporary = Path(stream.name)
            with source.open("rb") as source_stream:
                shutil.copyfileobj(source_stream, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)

    def _pointer_payload(
        self,
        manifest: dict[str, Any],
        revision: str,
        manifest_destination: str,
        manifest_sha: str,
        result_destination: str,
        result_sha: str,
    ) -> dict[str, Any]:
        artifacts = {
            artifact["role"]: {
                "path": artifact["destination"],
                "sha256": artifact["sha256"],
            }
            for artifact in manifest["artifacts"]
        }
        def path_for(*roles: str) -> str | None:
            for role in roles:
                if role in artifacts:
                    return artifacts[role]["path"]
            return None

        return {
            "schema_version": 1,
            "active_revision": revision,
            "promotion_state": "PROMOTED",
            "commit_point": str(uuid.uuid4()),
            "promotion_manifest_path": manifest_destination,
            "promotion_manifest_sha256": manifest_sha,
            "promotion_result_path": result_destination,
            "promotion_result_sha256": result_sha,
            "workbook_path": path_for("active-workbook", "revision-workbook"),
            "dependency_json_path": path_for(
                "active-dependency-json", "revision-dependency-json"
            ),
            "core_catalog_path": path_for("active-core-catalog", "revision-core-catalog"),
            "core_index_path": path_for("core-index", "revision-core-index"),
            "regression_manifest_path": path_for(
                "regression-manifest", "revision-regression-manifest"
            ),
            "artifacts": artifacts,
        }

    def promote(self, manifest_path: Path) -> dict[str, Any]:
        recovery_state = self.recover()
        if recovery_state == "RECOVERY_BLOCKED":
            raise ValueError("An incomplete promotion is RECOVERY_BLOCKED.")
        manifest_path = manifest_path.resolve()
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        revision = self._validate_manifest(manifest, manifest_path)
        pointer = self._load_pointer()
        expected_old = (manifest.get("current_pointer") or {}).get(
            "expected_active_revision"
        )
        if expected_old and pointer.get("active_revision") != expected_old:
            raise ValueError("Current pointer does not match expected active revision.")
        promotion_id = str(uuid.uuid4())
        revision_root = self.root / "resources/rule-evidence" / revision
        manifest_destination = (
            f"resources/rule-evidence/{revision}/promotion-manifest.json"
        )
        result_destination = f"resources/rule-evidence/{revision}/promotion-result.json"
        backups_root = (
            self.root / "resources/rule-evidence/.promotion-backups" / promotion_id
        )
        journal: dict[str, Any] = {
            "promotion_id": promotion_id,
            "rules_revision": revision,
            "state": "PREPARING",
            "expected_current_revision": expected_old,
            "old_pointer": pointer,
            "active_paths": [],
        }
        self._write_journal(journal)
        try:
            journal["state"] = "WRITING_REVISION"
            self._write_journal(journal)
            revision_root.mkdir(parents=True, exist_ok=True)
            active_artifacts = [
                artifact
                for artifact in manifest["artifacts"]
                if artifact["destination"].startswith("resources/")
                and not artifact["destination"].startswith("resources/rule-evidence/")
            ]
            revision_artifacts = [
                artifact
                for artifact in manifest["artifacts"]
                if artifact not in active_artifacts
            ]
            # Only revision-specific destinations are written in this phase.
            # Active compatibility files must remain untouched until their
            # backups and journal records exist in PREPARING_ACTIVE.
            for artifact in revision_artifacts:
                source = _resolve_source(self.root, manifest, artifact["source"])
                destination = _resolve(self.root, artifact["destination"])
                self._copy_atomic(source, destination)
                if sha256(destination) != artifact["sha256"]:
                    raise ValueError(
                        f"Destination SHA-256 mismatch for {artifact['role']}."
                    )
            self._copy_atomic(manifest_path, _resolve(self.root, manifest_destination))
            manifest_sha = sha256(_resolve(self.root, manifest_destination))
            journal["state"] = "PREPARING_ACTIVE"
            self._write_journal(journal)
            for artifact in active_artifacts:
                destination = _resolve(self.root, artifact["destination"])
                backup = backups_root / artifact["destination"].removeprefix(
                    "resources/"
                )
                record = {
                    "destination": artifact["destination"],
                    "backup": _relative(backup, self.root),
                    "old_sha256": sha256(destination) if destination.exists() else None,
                    "new_sha256": artifact["sha256"],
                    "replaced": False,
                }
                journal["active_paths"].append(record)
                if destination.exists():
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(destination, backup)
            journal["state"] = "ACTIVE_REPLACEMENT"
            self._write_journal(journal)
            for artifact in active_artifacts:
                destination = _resolve(self.root, artifact["destination"])
                self._copy_atomic(
                    _resolve_source(self.root, manifest, artifact["source"]),
                    destination,
                )
                if sha256(destination) != artifact["sha256"]:
                    raise ValueError(
                        f"Active destination SHA-256 mismatch for {artifact['role']}."
                    )
                for record in journal["active_paths"]:
                    if record["destination"] == artifact["destination"]:
                        record["replaced"] = True
            result = {
                "schema_version": 1,
                "promotion_id": promotion_id,
                "rules_revision": revision,
                "promotion_state": "READY_TO_COMMIT",
                "promotion_manifest_sha256": manifest_sha,
                "promoted_artifacts": {
                    artifact["role"]: artifact["sha256"]
                    for artifact in manifest["artifacts"]
                },
            }
            atomic_write(
                _resolve(self.root, result_destination), canonical(result) + b"\n"
            )
            result_sha = sha256(_resolve(self.root, result_destination))
            journal["state"] = "READY_TO_COMMIT"
            self._write_journal(journal)
            pointer_payload = self._pointer_payload(
                manifest,
                revision,
                manifest_destination,
                manifest_sha,
                result_destination,
                result_sha,
            )
            atomic_write(self.pointer_path, canonical(pointer_payload) + b"\n")
            journal["state"] = "COMMITTED"
            journal["new_pointer"] = pointer_payload
            self._write_journal(journal)
            return pointer_payload
        except Exception:
            if self._load_pointer().get("active_revision") != revision:
                self._rollback(journal)
                journal["state"] = "FAILED"
                self._write_journal(journal)
            raise

    def _rollback(self, journal: dict[str, Any]) -> None:
        for record in reversed(journal.get("active_paths", [])):
            destination = _resolve(self.root, record["destination"])
            backup = _resolve(self.root, record["backup"])
            if backup.exists():
                self._copy_atomic(backup, destination)
            elif record.get("old_sha256") is None and destination.exists():
                destination.unlink()

    def recover(self) -> str:
        if not self.journal_path.exists():
            return "NO_INCOMPLETE_PROMOTION"
        journal = json.loads(self.journal_path.read_text(encoding="utf-8"))
        if journal.get("state") in {"COMMITTED", "FAILED", "RECOVERED"}:
            return str(journal["state"])
        pointer_revision = self._load_pointer().get("active_revision")
        if pointer_revision == journal.get("rules_revision"):
            pointer = self._load_pointer()
            self._validate_pointer_artifacts(pointer)
            journal["state"] = "COMMITTED"
            journal["new_pointer"] = pointer
            self._write_journal(journal)
            return "ROLLED_FORWARD"
        expected_old = journal.get("expected_current_revision")
        if pointer_revision != expected_old:
            journal["state"] = "RECOVERY_BLOCKED"
            self._write_journal(journal)
            return "RECOVERY_BLOCKED"
        self._rollback(journal)
        journal["state"] = "RECOVERED"
        self._write_journal(journal)
        return "RECOVERED"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Promote one complete rules-evidence artifact set atomically."
    )
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--recover", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    executor = PromotionExecutor(arguments.root)
    if arguments.recover:
        print(json.dumps({"state": executor.recover()}, ensure_ascii=False))
    else:
        print(
            json.dumps(
                executor.promote(arguments.manifest), ensure_ascii=False, sort_keys=True
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
