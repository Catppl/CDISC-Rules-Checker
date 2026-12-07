"""Generate deterministic SDTMIG rules snapshot and classification artifacts."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cdisc_rules_checker.rules_snapshot import (
    build_classification,
    build_snapshot,
    sha256_file,
    sha256_tree,
    validate_snapshot_classification,
    write_json,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build pinned SDTMIG rules snapshot and completeness classification."
    )
    parser.add_argument("--core-python", type=Path)
    parser.add_argument("--core-script", type=Path)
    parser.add_argument("--cache-path", type=Path, required=True)
    parser.add_argument("--rules-revision", required=True)
    parser.add_argument("--snapshot-output", type=Path, required=True)
    parser.add_argument("--classification-output", type=Path, required=True)
    parser.add_argument(
        "--standard-version",
        action="append",
        dest="standard_versions",
        default=None,
        help="Repeat for each SDTMIG version; defaults to 3.2, 3.3 and 3.4.",
    )
    parser.add_argument(
        "--rules-json",
        type=Path,
        help="Test/replay input: JSON object mapping SDTMIG version to list-rules arrays.",
    )
    return parser


def _list_rules(
    core_python: Path, core_script: Path, cache_path: Path, version: str
) -> list[dict[str, Any]]:
    command = [
        str(core_python),
        str(core_script),
        "list-rules",
        "--cache-path",
        str(cache_path),
        "--standard",
        "sdtmig",
        "--version",
        version,
    ]
    completed = subprocess.run(command, check=True, capture_output=True, text=True)
    payload = json.loads(completed.stdout)
    if not isinstance(payload, list) or not all(
        isinstance(item, dict) for item in payload
    ):
        raise TypeError(
            f"CORE list-rules returned a non-object array for SDTMIG {version}."
        )
    return payload


def _load_rules_json(path: Path) -> dict[str, list[dict[str, Any]]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise TypeError("--rules-json must contain an object keyed by SDTMIG version.")
    result: dict[str, list[dict[str, Any]]] = {}
    for version, rules in payload.items():
        if not isinstance(rules, list) or not all(
            isinstance(item, dict) for item in rules
        ):
            raise TypeError(
                f"--rules-json version {version} must contain an object array."
            )
        result[str(version)] = rules
    return result


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    versions = list(dict.fromkeys(arguments.standard_versions or ["3.2", "3.3", "3.4"]))
    cache_path = arguments.cache_path.resolve()
    if not cache_path.is_dir():
        raise SystemExit(f"Cache path is not a directory: {cache_path}")
    if arguments.rules_json:
        rules_by_version = _load_rules_json(arguments.rules_json.resolve())
        source_pipeline = "fixed-list-rules-json"
    else:
        if not arguments.core_python or not arguments.core_script:
            raise SystemExit(
                "--core-python and --core-script are required without --rules-json."
            )
        rules_by_version = {
            version: _list_rules(
                arguments.core_python.resolve(),
                arguments.core_script.resolve(),
                cache_path,
                version,
            )
            for version in versions
        }
        source_pipeline = "core-list-rules"

    source: dict[str, Any] = {
        "source_pipeline": source_pipeline,
        "cache_path": cache_path.relative_to(ROOT).as_posix()
        if cache_path.is_relative_to(ROOT)
        else str(cache_path),
        "cache_sha256": sha256_tree(cache_path),
    }
    revision_file = ROOT / "vendor/RULES_REVISION.txt"
    if revision_file.is_file():
        source["rules_revision_file"] = revision_file.relative_to(ROOT).as_posix()
        source["rules_revision_file_sha256"] = sha256_file(revision_file)
    if arguments.core_script:
        core_script = arguments.core_script.resolve()
        if core_script.is_file() and core_script.is_relative_to(ROOT):
            source["core_script"] = core_script.relative_to(ROOT).as_posix()
    snapshot = build_snapshot(
        rules_by_version,
        rules_revision=arguments.rules_revision,
        source=source,
    )
    classification = build_classification(snapshot)
    validate_snapshot_classification(snapshot, classification)
    snapshot_output = arguments.snapshot_output.resolve()
    classification_output = arguments.classification_output.resolve()
    write_json(snapshot_output, snapshot)
    classification["source_snapshot_sha256"] = sha256_file(snapshot_output)
    write_json(classification_output, classification)
    print(
        f"Wrote {classification['summary']['total']} classification entries "
        f"for {len(snapshot['standard_versions'])} SDTMIG versions."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
