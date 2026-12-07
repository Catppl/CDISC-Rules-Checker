"""Validate rules snapshot/classification/comparison-set completeness."""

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
            f"Completeness output must not write active resources: {resolved}"
        )


def validate_completeness(
    *,
    snapshot_path: Path,
    classification_path: Path,
    comparison_set_path: Path,
    output_path: Path,
) -> dict[str, Any]:
    """Fail closed when any snapshot rule disappears before comparison."""

    _assert_staging(output_path)
    snapshot_path = snapshot_path.resolve()
    classification_path = classification_path.resolve()
    comparison_set_path = comparison_set_path.resolve()
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    classification = json.loads(classification_path.read_text(encoding="utf-8"))
    comparison_set = json.loads(comparison_set_path.read_text(encoding="utf-8"))
    revision = _text(snapshot.get("rules_revision"))
    classification_revision = _text(classification.get("rules_revision"))
    comparison_revision = _text(comparison_set.get("rules_revision"))
    if not (
        revision
        and classification_revision == revision
        and comparison_revision == revision
    ):
        raise ValueError(
            "Snapshot, classification and comparison-set revisions do not match."
        )
    validate_snapshot_classification(snapshot, classification)
    allowed = {
        "CROSS_DOMAIN_EVIDENCE",
        "DYNAMIC",
        "NON_CROSS_DOMAIN",
        "BLOCKED",
        "UNRESOLVED",
    }
    invalid = [
        (entry.get("sdtmig_version"), entry.get("core_id"), entry.get("classification"))
        for entry in classification.get("entries", [])
        if entry.get("classification") not in allowed
    ]
    eligible_rule_ids: set[tuple[str, str]] = set()
    for entry in classification.get("entries", []):
        if not entry.get("comparison_eligible"):
            continue
        eligible_rule_ids.add(
            (_text(entry.get("sdtmig_version")), _text(entry.get("core_id")))
        )
    actual_keys = {
        tuple(entry.get("comparison_key", []))
        for entry in comparison_set.get("entries", [])
    }
    actual_rule_ids = {
        (key[1], key[3])
        for key in actual_keys
        if len(key) == 4 and key[0] == revision
    }
    missing_rule_ids = sorted(eligible_rule_ids - actual_rule_ids)
    extra_rule_ids = sorted(actual_rule_ids - eligible_rule_ids)
    invalid_key_count = sum(
        len(key) != 4 or key[0] != revision for key in actual_keys
    )
    duplicate_key_count = len(comparison_set.get("entries", [])) - len(actual_keys)
    report = {
        "schema_version": 1,
        "rules_revision": revision,
        "source_pipeline": "rules-evidence-completeness-gate",
        "snapshot": _relative(snapshot_path),
        "snapshot_sha256": sha256_file(snapshot_path),
        "classification": _relative(classification_path),
        "classification_sha256": sha256_file(classification_path),
        "comparison_set": _relative(comparison_set_path),
        "comparison_set_sha256": sha256_file(comparison_set_path),
        "snapshot_id_count": sum(
            len(records) for records in (snapshot.get("rules") or {}).values()
        ),
        "classification_id_count": len(classification.get("entries", [])),
        "comparison_actual_key_count": len(actual_keys),
        "eligible_rule_id_count": len(eligible_rule_ids),
        "comparison_rule_id_count": len(actual_rule_ids),
        "comparison_key_completeness_scope": (
            "eligible CORE ID coverage only; concrete target expansion is "
            "proven separately by the rules-derived inventory provenance"
        ),
        "invalid_classifications": invalid,
        "missing_comparison_rule_ids": missing_rule_ids,
        "extra_comparison_rule_ids": extra_rule_ids,
        "invalid_comparison_key_count": invalid_key_count,
        "duplicate_comparison_key_count": duplicate_key_count,
        "passed": not invalid
        and not missing_rule_ids
        and not extra_rule_ids
        and not invalid_key_count
        and not duplicate_key_count,
    }
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(output_path, report)
    if not report["passed"]:
        raise ValueError(
            f"Rules evidence completeness gate failed; see {_relative(output_path)}"
        )
    return report


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate rules evidence completeness before promotion."
    )
    parser.add_argument("--rules-snapshot", type=Path, required=True)
    parser.add_argument("--classification", type=Path, required=True)
    parser.add_argument("--comparison-set", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    result = validate_completeness(
        snapshot_path=arguments.rules_snapshot,
        classification_path=arguments.classification,
        comparison_set_path=arguments.comparison_set,
        output_path=arguments.output,
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
