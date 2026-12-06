"""Build a traceable coverage report from the global manifest and CORE summary."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any


def build(manifest_path: Path, core_summary_path: Path) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    summary = json.loads(core_summary_path.read_text(encoding="utf-8"))
    by_scenario = {item["scenario_id"]: item for item in summary["results"]}
    rows: list[dict[str, Any]] = []
    for scenario in manifest["scenarios"]:
        actual = by_scenario.get(scenario["scenario_id"], {})
        scopes = {item["scope"]: item for item in actual.get("scopes", [])}
        for ref in scenario.get("evidence_refs", []):
            core_id = str(ref.get("core_id") or "")
            for variant, scope_name in (
                ("dependency-negative-target-only", "target-only"),
                ("dependency-positive-mapped-context", "mapped-context"),
                ("dependency-positive-full-study", "full-study"),
            ):
                scope = scopes.get(scope_name, {})
                outcome = scope.get("core_outcomes", {}).get(core_id, {})
                rows.append(
                    {
                        "scenario_id": scenario["scenario_id"],
                        "sdtmig_version": scenario["sdtmig_version"],
                        "target_domain": scenario["target_domain"],
                        "target_domain_pattern": scenario["target_domain_pattern"],
                        "related_domain": ref.get("related_domain"),
                        "relationship_type": ref.get("relationship_type"),
                        "core_id": core_id,
                        "excel_sheet": ref.get("sheet"),
                        "excel_row": ref.get("row"),
                        "variant": variant,
                        "input_scope": scope_name,
                        "expected_context_domains": scenario[
                            "expected_context_domains"
                        ],
                        "actual_context_domains": actual.get(
                            "actual_resolver_context_domains", []
                        ),
                        "expected_rule_status": "not asserted; resolver boundary",
                        "actual_rule_status": outcome.get("status"),
                        "actual_skip_reason": outcome.get("skip_reason"),
                        "actual_target_issues": outcome.get("target_issues", []),
                        "selection_status": actual.get("selection_status"),
                        "comparison_status": actual.get("comparison_status"),
                        "status": (
                            actual.get("comparison_status")
                            if actual.get("selection_status") == "PASS"
                            and actual.get("comparison_status", "").startswith("PASS")
                            else actual.get("comparison_status")
                            or actual.get("selection_status")
                        ),
                    }
                )
    for item in manifest.get("unmapped_evidence_rows", []):
        rows.append(
            {
                "scenario_id": None,
                "sdtmig_version": item.get("sdtmig_version"),
                "target_domain": item.get("target_domain_scope"),
                "target_domain_pattern": item.get("target_domain_scope"),
                "related_domain": item.get("related_domain"),
                "relationship_type": item.get("relationship_type"),
                "core_id": item.get("core_id"),
                "excel_sheet": item.get("sheet"),
                "excel_row": item.get("row"),
                "variant": "not-applicable-unmapped",
                "input_scope": None,
                "expected_context_domains": [],
                "actual_context_domains": [],
                "expected_rule_status": "not determinable",
                "actual_rule_status": None,
                "actual_skip_reason": item.get("reason"),
                "actual_target_issues": [],
                "selection_status": "NOT_APPLICABLE",
                "comparison_status": "BLOCKED_UNMAPPED_EVIDENCE",
                "status": "BLOCKED_UNMAPPED_EVIDENCE",
            }
        )
    status_counts = Counter(row["status"] for row in rows)
    return {
        "source_manifest": str(manifest_path),
        "source_core_summary": str(core_summary_path),
        "rules_revision": manifest["rules_revision"],
        "rows": rows,
        "summary": {
            "evidence_rows": len(manifest.get("evidence_rows", [])),
            "logical_fixture_sets": len(manifest["scenarios"]),
            "coverage_rows": len(rows),
            "positive_variants": sum(
                row["variant"]
                in {
                    "dependency-positive-mapped-context",
                    "dependency-positive-full-study",
                }
                for row in rows
            ),
            "negative_variants": sum(
                row["variant"] == "dependency-negative-target-only" for row in rows
            ),
            "status_counts": dict(sorted(status_counts.items())),
            "uncovered": sum(
                row["status"] not in {"PASS", "PASS_WITH_NATIVE_REASON_DIFFERENCE"}
                for row in rows
            ),
            "sas7bdat": "BLOCKED: no legal writer or reviewed fixture",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--core-summary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = build(args.manifest.resolve(), args.core_summary.resolve())
    args.output.resolve().write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(result["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
