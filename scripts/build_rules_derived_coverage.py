"""Build a staging coverage summary from the independent full-study chain."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from cdisc_rules_checker.rules_snapshot import sha256_file, write_json

ROOT = Path(__file__).resolve().parents[1]


def _relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def _assert_staging(path: Path) -> None:
    resolved = path.resolve()
    resources = (ROOT / "resources").resolve()
    if resolved == resources or resources in resolved.parents:
        raise ValueError(f"Coverage output must not write active resources: {resolved}")


def build(
    *, manifest_path: Path, comparison_path: Path, output_path: Path
) -> dict[str, Any]:
    _assert_staging(output_path)
    manifest_path = manifest_path.resolve()
    comparison_path = comparison_path.resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    comparison = json.loads(comparison_path.read_text(encoding="utf-8"))
    revision = str(manifest.get("rules_revision") or "").strip()
    if not revision or revision != str(comparison.get("rules_revision") or ""):
        raise ValueError("Full-study manifest and comparison revisions differ.")
    comparison_by_key = {
        (
            str(entry.get("sdtmig_version") or ""),
            str(entry.get("target_domain") or ""),
            str(entry.get("core_id") or ""),
        ): entry
        for entry in comparison.get("entries", [])
    }
    rows: list[dict[str, Any]] = []
    for entry in manifest.get("entries", []):
        version = str(entry.get("sdtmig_version") or "")
        target = str(entry.get("target_domain") or "")
        core_id = str(entry.get("core_id") or "")
        if not core_id:
            continue
        actual = comparison_by_key.get((version, target, core_id))
        comparison_status = actual.get("comparison_status") if actual else "UNCOVERED"
        validation_state = {
            "MATCH": "VALIDATED",
            "EXPECTED_CONTEXT_DIFFERENCE": "VALIDATED_WITH_NATIVE_DIFFERENCE",
            "DIFFERENCE": "DIFFERENCE",
            "BLOCKED": "BLOCKED",
            "UNCOVERED": "UNCOVERED",
        }.get(comparison_status, "NOT_RUN")
        rows.append(
            {
                "rules_revision": revision,
                "sdtmig_version": version,
                "target_domain": target,
                "target_domain_pattern": entry.get("target_domain_pattern"),
                "core_id": core_id,
                "scenario_id": entry.get("scenario_id"),
                "related_domains": entry.get("related_domains_from_rules", []),
                "fixture_type": entry.get("fixture_type"),
                "fixture_path": entry.get("fixture_path"),
                "fixture_declaration_status": entry.get("status"),
                "post_run_validation_state": validation_state,
                "comparison_status": comparison_status,
                "comparison_reason": (
                    actual.get("comparison_reason")
                    if actual
                    else "No normalized comparison entry."
                ),
            }
        )
    rows.sort(
        key=lambda row: (
            row["sdtmig_version"],
            row["target_domain"],
            row["core_id"],
            row["scenario_id"] or "",
        )
    )
    status_counts = Counter(row["comparison_status"] for row in rows)
    payload = {
        "schema_version": 1,
        "source_pipeline": "rules-derived-full-study-coverage",
        "rules_revision": revision,
        "source_full_study_manifest": _relative(manifest_path),
        "source_full_study_manifest_sha256": sha256_file(manifest_path),
        "source_comparison": _relative(comparison_path),
        "source_comparison_sha256": sha256_file(comparison_path),
        "rows": rows,
        "summary": {
            "evidence_rows": len(rows),
            "logical_fixture_sets": len(
                {row["scenario_id"] for row in rows if row["scenario_id"]}
            ),
            "status_counts": dict(sorted(status_counts.items())),
            "post_run_validation_counts": dict(
                sorted(Counter(row["post_run_validation_state"] for row in rows).items())
            ),
            "uncovered": sum(
                row["comparison_status"] in {"UNCOVERED", "BLOCKED", "DIFFERENCE"}
                for row in rows
            ),
        },
    }
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(output_path, payload)
    return {
        "output": _relative(output_path),
        "rules_revision": revision,
        **payload["summary"],
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--comparison", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main() -> int:
    args = _parser().parse_args()
    print(
        json.dumps(
            build(
                manifest_path=args.manifest,
                comparison_path=args.comparison,
                output_path=args.output,
            ),
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
