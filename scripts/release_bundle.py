from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from cdisc_rules_checker.release_manifest import load_release_manifest

APP_VERSION = "0.1.0"
TRUSTED_HOSTS = ("pypi.org", "files.pythonhosted.org")


def digest_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def digest_tree(path: Path) -> str:
    if path.is_file():
        return digest_file(path)
    if not path.is_dir():
        raise ValueError(f"Rules path does not exist: {path}")
    digest = hashlib.sha256()
    files = sorted(item for item in path.rglob("*") if item.is_file())
    if not files:
        raise ValueError(f"Rules path is empty: {path}")
    for item in files:
        relative = item.relative_to(path).as_posix().encode("utf-8")
        digest.update(len(relative).to_bytes(8, "big"))
        digest.update(relative)
        digest.update(bytes.fromhex(digest_file(item)))
    return digest.hexdigest()


def write_manifest(bundle: Path, rules_revision: str) -> Path:
    root = bundle.resolve()
    executable = root / "CDISC-Rules-Checker.exe"
    core = root / "_internal" / "core"
    catalog = root / "_internal" / "resources" / "core-rule-catalog.json"
    rules = core / "resources" / "cache"
    requirements = core / "requirements.txt"
    for path, description in (
        (executable, "executable"),
        (core / "core.py", "CORE"),
        (catalog, "rule catalog"),
        (rules, "rules"),
        (requirements, "CORE requirements"),
    ):
        if not path.exists():
            raise ValueError(f"Missing packaged {description}: {path}")
    revision = rules_revision.strip()
    if not revision:
        raise ValueError("Rules revision must not be empty.")
    requirements_hash = digest_file(requirements)
    runtime_id = f"core-1.0.0-{requirements_hash[:12]}"
    rules_hash = digest_tree(rules)
    payload = {
        "component": "cdisc-rules-checker",
        "distribution": "standalone",
        "component_version": APP_VERSION,
        "development_phase": "P1-standalone-windows-bundle",
        "engine_mode": "verisian-core-sql",
        "engine_version": "1.0.0",
        "runtime_mode": "managed-pip",
        "runtime_id": runtime_id,
        "runtime_requirements_path": "_internal/core/requirements.txt",
        "runtime_requirements_sha256": requirements_hash,
        "executable": "CDISC-Rules-Checker.exe",
        "executable_sha256": digest_file(executable),
        "rule_catalog": "_internal/resources/core-rule-catalog.json",
        "arguments": [
            "--core-root",
            "_internal/core",
            "--rule-catalog",
            "_internal/resources/core-rule-catalog.json",
            "--runtime-mode",
            "managed-pip",
            "--runtime-requirements",
            "_internal/core/requirements.txt",
            "--runtime-id",
            runtime_id,
            "--trusted-host",
            TRUSTED_HOSTS[0],
            "--trusted-host",
            TRUSTED_HOSTS[1],
            "--rules-revision",
            revision,
            "--rules-sha256",
            rules_hash,
        ],
        "rules_revision": revision,
        "rules_path": "_internal/core/resources/cache",
        "rules_sha256": rules_hash,
        "protocol_version": 1,
        "target_platform": "windows-11-x64",
        "supported_standard": "SDTMIG",
        "supported_standard_versions": ["3.2", "3.3", "3.4"],
        "supported_formats": ["xpt", "sas7bdat"],
        "validation_available": True,
    }
    destination = root / "release-manifest.json"
    destination.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return destination


def verify_manifest(path: Path) -> None:
    load_release_manifest(path.resolve())


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build and verify CDISC release metadata"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    write = subparsers.add_parser("write")
    write.add_argument("--bundle", type=Path, required=True)
    write.add_argument("--rules-revision", required=True)
    verify = subparsers.add_parser("verify")
    verify.add_argument("--manifest", type=Path, required=True)
    arguments = parser.parse_args()
    if arguments.command == "write":
        print(write_manifest(arguments.bundle, arguments.rules_revision))
    else:
        verify_manifest(arguments.manifest)
        print(f"Verified release manifest: {arguments.manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
