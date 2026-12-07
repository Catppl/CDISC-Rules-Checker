"""Build the canonical comparison rule set from rules snapshot metadata.

Excel evidence is intentionally not an input.  It is optional traceability
later, never a gate for a CORE ID to enter comparison.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cdisc_rules_checker.rules_snapshot import (
    sha256_file,
    validate_snapshot_classification,
    write_json,
)


def _relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def _text(value: object) -> str:
    return "" if value is None else str(value).strip()


def _assert_staging(path: Path) -> None:
    resolved = path.resolve()
    resources = (ROOT / "resources").resolve()
    if resolved == resources or resources in resolved.parents:
        raise ValueError(
            f"Comparison output must not write active resources: {resolved}"
        )


def _targets(entry: dict[str, Any], inventory: dict[str, set[str]]) -> list[str]:
    values = entry.get("target_domains") or []
    if isinstance(values, str):
        values = [values]
    raw_targets = [_text(value).upper() for value in values if _text(value)]
    exclusions = [
        _text(value).upper()
        for value in entry.get("domain_exclusions", [])
        if _text(value)
    ]
    if not raw_targets and not exclusions:
        raw_targets = [
            value.strip().upper()
            for value in _text(entry.get("target_domain_pattern")).split(",")
            if value.strip()
        ]
    version = _text(entry.get("sdtmig_version"))
    concrete: list[str] = []
    unresolved = False
    if not raw_targets and exclusions:
        concrete.extend(
            sorted(
                domain
                for domain in inventory.get(version, set())
                if not any(_matches_pattern(domain, pattern) for pattern in exclusions)
            )
        )
    for value in raw_targets:
        if value == "ALL":
            concrete.extend(sorted(inventory.get(version, set())))
        elif value.endswith("--"):
            prefix = value[:-2]
            concrete.extend(
                sorted(
                    domain
                    for domain in inventory.get(version, set())
                    if domain.startswith(prefix)
                )
            )
        elif len(value) in {2, 4, 6}:
            concrete.append(value)
        else:
            unresolved = True
    # A pattern with no independent inventory expansion remains explicit and
    # unresolved instead of becoming a false READY target.
    if unresolved or not concrete:
        concrete.append("<UNRESOLVED>")
    return list(dict.fromkeys(concrete))


def _matches_pattern(domain: str, pattern: str) -> bool:
    pattern = pattern.upper()
    return domain == pattern or (
        pattern.endswith("--") and domain.startswith(pattern[:-2])
    )


def _load_inventory(path: Path | None) -> dict[str, set[str]]:
    if path is None:
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("inventory_role") not in {None, "expected-domain-universe"}:
        raise ValueError(
            "Comparison inventory must be an expected-domain-universe artifact."
        )
    raw = payload.get("expected_domain_inventory") or payload.get("domain_inventory") or {}
    if not isinstance(raw, dict):
        raise TypeError("Domain inventory must be an object keyed by SDTMIG version.")
    return {
        str(version): {str(domain).upper() for domain in domains}
        for version, domains in raw.items()
        if isinstance(domains, list)
    }


def _load_fixture_metadata(path: Path | None) -> dict[tuple[str, str, str], dict[str, Any]]:
    if path is None:
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    entries = payload.get("entries") or []
    metadata: dict[tuple[str, str, str], dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        key = (
            _text(entry.get("sdtmig_version")),
            _text(entry.get("target_domain")).upper(),
            _text(entry.get("core_id")),
        )
        if all(key):
            metadata[key] = {
                "fixture_declaration_status": entry.get("status"),
                "fixture_path": entry.get("fixture_path"),
                "fixture_type": entry.get("fixture_type"),
            }
    return metadata


def _load_rule_specific_targets(
    path: Path | None, revision: str
) -> dict[tuple[str, str], list[dict[str, Any]]]:
    if path is None:
        return {}
    payload = json.loads(path.resolve().read_text(encoding="utf-8"))
    if _text(payload.get("rules_revision")) != revision:
        raise ValueError("Rule-specific fixture manifest revision does not match rules revision.")
    result: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for scenario in payload.get("scenarios", []):
        version = _text(scenario.get("sdtmig_version"))
        core_id = _text(scenario.get("core_id"))
        target = _text(scenario.get("target_domain")).upper()
        if not version or not core_id or not target:
            raise ValueError(f"Incomplete rule-specific scenario: {scenario}")
        result.setdefault((version, core_id), []).append(scenario)
    return result


def build_comparison_set(
    *,
    snapshot_path: Path,
    classification_path: Path,
    output_path: Path,
    domain_inventory_path: Path | None = None,
    fixture_manifest_path: Path | None = None,
    rule_specific_manifest_path: Path | None = None,
) -> dict[str, Any]:
    """Create a deterministic comparison set from snapshot/classification only."""

    _assert_staging(output_path)
    snapshot_path = snapshot_path.resolve()
    classification_path = classification_path.resolve()
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    classification = json.loads(classification_path.read_text(encoding="utf-8"))
    domain_inventory_path = (
        domain_inventory_path.resolve() if domain_inventory_path else None
    )
    inventory = _load_inventory(domain_inventory_path)
    fixture_manifest_path = (
        fixture_manifest_path.resolve() if fixture_manifest_path else None
    )
    fixture_metadata = _load_fixture_metadata(fixture_manifest_path)
    rule_specific_path = (
        rule_specific_manifest_path.resolve()
        if rule_specific_manifest_path
        else None
    )
    revision = _text(snapshot.get("rules_revision"))
    if revision != _text(classification.get("rules_revision")):
        raise ValueError("Rules snapshot and classification revisions do not match.")
    validate_snapshot_classification(snapshot, classification)
    rule_specific_targets = _load_rule_specific_targets(rule_specific_path, revision)

    entries: list[dict[str, Any]] = []
    for source_entry in classification.get("entries", []):
        if not source_entry.get("comparison_eligible"):
            continue
        version = _text(source_entry.get("sdtmig_version"))
        core_id = _text(source_entry.get("core_id"))
        targets = _targets(source_entry, inventory)
        specific = rule_specific_targets.get((version, core_id), [])
        if targets == ["<UNRESOLVED>"] and specific:
            targets = list(
                dict.fromkeys(
                    _text(item.get("target_domain")).upper() for item in specific
                )
            )
        for target in targets:
            status = "READY" if target != "<UNRESOLVED>" else "UNRESOLVED"
            reason = "rules snapshot classification entry"
            fixture_info = fixture_metadata.get((version, target, core_id), {})
            fixture_status = fixture_info.get("fixture_declaration_status")
            if status == "READY" and fixture_status in {"BLOCKED", "UNEXECUTED"}:
                status = "BLOCKED"
                reason = (
                    "Expected target domain is present in the independent rules "
                    "inventory, but no executable fixture is available."
                )
            if status == "UNRESOLVED":
                reason = (
                    "Target domain is a pattern (ALL/SUPP--/AP--) or is otherwise "
                    "not a concrete executable domain."
                )
            elif not source_entry.get("target_domains") and source_entry.get(
                "domain_exclusions"
            ):
                reason = (
                    "Expanded from independent inventory minus rules snapshot "
                    "domain exclusions."
                )
            if target != "<UNRESOLVED>" and specific:
                reason = "Expanded from a read-back-verified rule-specific fixture manifest."
            entries.append(
                {
                    "rules_revision": revision,
                    "sdtmig_version": version,
                    "target_domain": target,
                    "core_id": core_id,
                    "comparison_key": [revision, version, target, core_id],
                    "classification": source_entry.get("classification"),
                    "rule_hash": source_entry.get("rule_hash"),
                    "target_domain_pattern": source_entry.get("target_domain_pattern"),
                    "domain_exclusions": sorted(
                        {
                            _text(value).upper()
                            for value in source_entry.get("domain_exclusions", [])
                            if _text(value)
                        }
                    ),
                    "related_domains": sorted(
                        {
                            _text(value).upper()
                            for value in source_entry.get("related_domains", [])
                            if _text(value)
                        }
                    ),
                    "dynamic_markers": list(source_entry.get("dynamic_markers", [])),
                    "status": status,
                    "reason": reason,
                    "excel_evidence": None,
                    "fixture_type": "rule-specific" if specific else "generic",
                    "fixture_declaration_status": fixture_status,
                    "fixture_path": fixture_info.get("fixture_path"),
                }
            )
    entries.sort(key=lambda item: tuple(item["comparison_key"]))
    payload = {
        "schema_version": 1,
        "rules_revision": revision,
        "source_pipeline": "rules-snapshot-comparison-set",
        "rules_snapshot": _relative(snapshot_path),
        "rules_snapshot_sha256": sha256_file(snapshot_path),
        "classification": _relative(classification_path),
        "classification_sha256": sha256_file(classification_path),
        "expected_domain_inventory": (
            str(domain_inventory_path.relative_to(ROOT).as_posix())
            if domain_inventory_path and domain_inventory_path.is_relative_to(ROOT)
            else str(domain_inventory_path) if domain_inventory_path else None
        ),
        "expected_domain_inventory_sha256": (
            sha256_file(domain_inventory_path) if domain_inventory_path else None
        ),
        "inventory_role": "expected-domain-universe" if domain_inventory_path else None,
        "fixture_manifest": (
            _relative(fixture_manifest_path) if fixture_manifest_path else None
        ),
        "fixture_manifest_sha256": (
            sha256_file(fixture_manifest_path) if fixture_manifest_path else None
        ),
        "rule_specific_manifest": (
            _relative(rule_specific_path) if rule_specific_path else None
        ),
        "rule_specific_manifest_sha256": (
            sha256_file(rule_specific_path) if rule_specific_path else None
        ),
        "comparison_key": [
            "rules_revision",
            "sdtmig_version",
            "target_domain",
            "core_id",
        ],
        "excel_evidence_required": False,
        "entries": entries,
    }
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(output_path, payload)
    return {
        "output": _relative(output_path),
        "rules_revision": revision,
        "entry_count": len(entries),
        "ready": sum(entry["status"] == "READY" for entry in entries),
        "unresolved": sum(entry["status"] == "UNRESOLVED" for entry in entries),
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build the rules-snapshot-driven comparison rule set."
    )
    parser.add_argument("--rules-snapshot", type=Path, required=True)
    parser.add_argument("--classification", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--domain-inventory",
        type=Path,
        help="Independent rules-derived full-study inventory used to expand target patterns.",
    )
    parser.add_argument(
        "--fixture-manifest",
        type=Path,
        help="Rules-derived full-study manifest used only for available fixture declaration metadata.",
    )
    parser.add_argument(
        "--rule-specific-manifest",
        type=Path,
        help="Read-back-verified rule-specific scenarios used to expand matching unresolved patterns.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    result = build_comparison_set(
        snapshot_path=arguments.rules_snapshot,
        classification_path=arguments.classification,
        output_path=arguments.output,
        domain_inventory_path=arguments.domain_inventory,
        fixture_manifest_path=arguments.fixture_manifest,
        rule_specific_manifest_path=arguments.rule_specific_manifest,
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
