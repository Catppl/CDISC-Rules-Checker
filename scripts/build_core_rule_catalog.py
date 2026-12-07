from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

SOURCE_ROOT = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SOURCE_ROOT))

from cdisc_rules_checker.rule_catalog import RuleCatalog
from cdisc_rules_checker.rules_snapshot import sha256_file


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build the local CORE ID to SDTMIG metadata catalog."
    )
    parser.add_argument("--core-python", type=Path)
    parser.add_argument("--core-script", type=Path)
    parser.add_argument("--cache-path", type=Path)
    parser.add_argument(
        "--rules-snapshot",
        type=Path,
        help="Use a previously generated rules snapshot instead of invoking CORE.",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rules-revision", required=True)
    parser.add_argument("--rules-sha256", default="")
    parser.add_argument(
        "--standard-version",
        action="append",
        dest="standard_versions",
        default=None,
    )
    return parser


def _list_rules(arguments: argparse.Namespace, version: str) -> list[dict]:
    if (
        not arguments.core_python
        or not arguments.core_script
        or not arguments.cache_path
    ):
        raise SystemExit(
            "--core-python, --core-script and --cache-path are required "
            "when --rules-snapshot is not supplied."
        )
    command = [
        str(arguments.core_python),
        str(arguments.core_script),
        "list-rules",
        "--cache-path",
        str(arguments.cache_path),
        "--standard",
        "sdtmig",
        "--version",
        version,
    ]
    completed = subprocess.run(command, check=True, capture_output=True, text=True)
    payload = json.loads(completed.stdout)
    if not isinstance(payload, list):
        raise TypeError(f"CORE list-rules returned a non-list for SDTMIG {version}.")
    return [item for item in payload if isinstance(item, dict)]


def _snapshot_rules(path: Path, version: str) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    rules = payload.get("rules") if isinstance(payload, dict) else None
    if not isinstance(rules, dict) or not isinstance(rules.get(version), list):
        raise TypeError(f"Rules snapshot has no rule array for SDTMIG {version}.")
    result: list[dict] = []
    for record in rules[version]:
        if not isinstance(record, dict) or not isinstance(record.get("rule"), dict):
            raise TypeError(
                f"Rules snapshot contains an invalid record for SDTMIG {version}."
            )
        result.append(record["rule"])
    return result


def main() -> int:
    arguments = _parser().parse_args()
    entries = []
    standard_versions = arguments.standard_versions or ["3.2", "3.3", "3.4"]
    if arguments.rules_snapshot and not arguments.rules_snapshot.is_file():
        raise SystemExit(f"Rules snapshot was not found: {arguments.rules_snapshot}")
    if not arguments.rules_snapshot and (
        not arguments.core_python
        or not arguments.core_script
        or not arguments.cache_path
    ):
        raise SystemExit(
            "Provide --rules-snapshot or all of --core-python, --core-script and --cache-path."
        )
    source_pipeline = "core-list-rules"
    source_snapshot_sha256 = ""
    snapshot_payload = None
    if arguments.rules_snapshot:
        snapshot_payload = json.loads(
            arguments.rules_snapshot.resolve().read_text(encoding="utf-8")
        )
        if snapshot_payload.get("rules_revision") != arguments.rules_revision:
            raise ValueError("Rules snapshot and --rules-revision do not match.")
        source_pipeline = "rules-snapshot"
        source_snapshot_sha256 = sha256_file(arguments.rules_snapshot.resolve())
        if not arguments.rules_sha256:
            arguments.rules_sha256 = (
                snapshot_payload.get("source", {}).get("cache_sha256", "")
                if isinstance(snapshot_payload, dict)
                else ""
            )
    for version in dict.fromkeys(standard_versions):
        rules = (
            _snapshot_rules(arguments.rules_snapshot.resolve(), version)
            if arguments.rules_snapshot
            else _list_rules(arguments, version)
        )
        catalog = RuleCatalog.from_rules(
            rules,
            standard="SDTMIG",
            standard_version=version,
            rules_revision=arguments.rules_revision,
            rules_sha256=arguments.rules_sha256,
        )
        entries.extend(catalog.entries)
    output = arguments.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(
            {
                "catalog_version": 1,
                "rules_revision": arguments.rules_revision,
                "rules_sha256": arguments.rules_sha256,
                "source_pipeline": source_pipeline,
                "source_snapshot_sha256": source_snapshot_sha256,
                "entries": [asdict(entry) for entry in entries],
            },
            ensure_ascii=False,
            separators=(",", ":"),
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(entries)} catalog entries to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
