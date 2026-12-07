"""Build the logical CORE ID index for the existing global corpus.

The index is metadata only.  It never copies or regenerates XPT fixtures and
never derives CORE IDs from file names.  CORE IDs and evidence references come
from the existing global manifest; validation state comes from core-summary and
coverage metadata when available.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "tests/fixtures/sdtm_cross_domain/global/manifest.json"
DEFAULT_CORE_SUMMARY = (
    ROOT / "tests/fixtures/sdtm_cross_domain/global/core-summary.json"
)
DEFAULT_COVERAGE = ROOT / "tests/fixtures/sdtm_cross_domain/global/coverage-report.json"
DEFAULT_OUTPUT = ROOT / "tests/fixtures/sdtm_cross_domain/global/core-index.json"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _repo_relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError as error:
        raise ValueError(f"Index source must be inside repository: {path}") from error


def _scope_statuses(
    summary: dict[str, Any], scenario_id: str, core_id: str
) -> dict[str, Any]:
    result = next(
        (
            item
            for item in summary.get("results", [])
            if item.get("scenario_id") == scenario_id
        ),
        {},
    )
    scopes: dict[str, Any] = {}
    for scope in result.get("scopes", []):
        outcome = scope.get("core_outcomes", {}).get(core_id, {})
        scopes[scope.get("scope", "")] = {
            "status": outcome.get("status"),
            "skip_reason": outcome.get("skip_reason"),
            "target_issue_count": len(outcome.get("target_issues", [])),
        }
    return scopes


def _coverage_statuses(
    coverage: dict[str, Any],
    scenario_id: str,
    core_id: str,
    excel_sheet: str,
    excel_row: int,
) -> dict[str, Any]:
    rows = [
        row
        for row in coverage.get("rows", [])
        if row.get("scenario_id") == scenario_id
        and row.get("core_id") == core_id
        and row.get("excel_sheet") == excel_sheet
        and row.get("excel_row") == excel_row
    ]
    return {
        "status": sorted({row.get("status") for row in rows if row.get("status")}),
        "variants": [
            {
                "variant": row.get("variant"),
                "input_scope": row.get("input_scope"),
                "status": row.get("status"),
                "actual_rule_status": row.get("actual_rule_status"),
            }
            for row in rows
        ],
    }


def _unmapped_entry(manifest: dict[str, Any], ref: dict[str, Any]) -> dict[str, Any]:
    """Represent evidence with no safe fixture scenario without inventing one."""

    blocked_status = ref.get("status") or "BLOCKED_UNMAPPED_EVIDENCE"
    return {
        "core_id": str(ref["core_id"]),
        "rules_revision": manifest["rules_revision"],
        "sdtmig_version": ref.get("sdtmig_version"),
        "target_domain": ref.get("target_domain_scope"),
        "target_domain_pattern": ref.get("target_domain_scope"),
        "scenario_id": None,
        "related_domain": ref.get("related_domain"),
        "relationship_type": ref.get("relationship_type"),
        "evidence_source": {
            "sheet": ref.get("sheet"),
            "row": ref.get("row"),
            "target_domain_scope": ref.get("target_domain_scope"),
            "source_reference": None,
        },
        "fixture_type": "unmapped",
        "fixture_requirement": "unmapped-evidence",
        "fixture_scenario": None,
        "fixture_path": None,
        "rule_specific_fixture": None,
        "validation": {
            "selection_status": blocked_status,
            "comparison_status": blocked_status,
            "scope_status": {},
            "coverage": {"status": [blocked_status], "variants": []},
            "disposition": None,
            "disposition_source": None,
            "block_reason": ref.get("reason"),
        },
    }


def build_index(
    manifest_path: Path,
    output_path: Path,
    core_summary_path: Path | None = None,
    coverage_path: Path | None = None,
) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    summary = (
        json.loads(core_summary_path.read_text(encoding="utf-8"))
        if core_summary_path and core_summary_path.exists()
        else {}
    )
    coverage = (
        json.loads(coverage_path.read_text(encoding="utf-8"))
        if coverage_path and coverage_path.exists()
        else {}
    )
    fixture_root = manifest_path.parent
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for scenario in manifest.get("scenarios", []):
        scenario_id = scenario["scenario_id"]
        fixture_path = fixture_root / scenario_id
        for ref in scenario.get("evidence_refs", []):
            core_id = str(ref.get("core_id") or "").strip()
            if not core_id:
                continue
            sheet = str(ref.get("sheet") or "")
            row_number = int(ref["row"])
            grouped[core_id].append(
                {
                    "core_id": core_id,
                    "rules_revision": manifest["rules_revision"],
                    "sdtmig_version": scenario["sdtmig_version"],
                    "target_domain": scenario["target_domain"],
                    "target_domain_pattern": scenario["target_domain_pattern"],
                    "scenario_id": scenario_id,
                    "related_domain": ref.get("related_domain"),
                    "relationship_type": ref.get("relationship_type"),
                    "evidence_source": {
                        "sheet": sheet,
                        "row": row_number,
                        "target_domain_scope": ref.get("target_domain_scope"),
                        "source_reference": ref.get("source_reference"),
                    },
                    "fixture_type": "generic",
                    "fixture_requirement": "generic",
                    "fixture_scenario": scenario_id,
                    "fixture_path": _repo_relative(fixture_path),
                    "rule_specific_fixture": None,
                    "validation": {
                        "selection_status": next(
                            (
                                item.get("selection_status")
                                for item in summary.get("results", [])
                                if item.get("scenario_id") == scenario_id
                            ),
                            None,
                        ),
                        "comparison_status": next(
                            (
                                item.get("comparison_status")
                                for item in summary.get("results", [])
                                if item.get("scenario_id") == scenario_id
                            ),
                            None,
                        ),
                        "scope_status": _scope_statuses(summary, scenario_id, core_id),
                        "coverage": _coverage_statuses(
                            coverage, scenario_id, core_id, sheet, row_number
                        ),
                        "disposition": None,
                        "disposition_source": None,
                    },
                }
            )
    for ref in manifest.get("unmapped_evidence_rows", []):
        core_id = str(ref.get("core_id") or "").strip()
        if core_id:
            grouped[core_id].append(_unmapped_entry(manifest, ref))
    for entries in grouped.values():
        entries.sort(
            key=lambda item: (
                item["sdtmig_version"],
                item["target_domain"],
                item["scenario_id"] or "",
                item["evidence_source"]["sheet"],
                item["evidence_source"]["row"],
                item["related_domain"] or "",
                item["validation"].get("block_reason") or "",
            )
        )
    manifest_core_ids = sorted(
        {
            str(ref.get("core_id"))
            for scenario in manifest.get("scenarios", [])
            for ref in scenario.get("evidence_refs", [])
            if ref.get("core_id")
        }
        | {
            str(ref.get("core_id"))
            for ref in manifest.get("unmapped_evidence_rows", [])
            if ref.get("core_id")
        }
    )
    index_core_ids = sorted(grouped)
    return {
        "schema_version": 1,
        "index_type": "CORE ID logical validation index",
        "rules_revision": manifest["rules_revision"],
        "rules_cache_sha256": manifest.get("rules_cache_sha256"),
        "source_manifest": _repo_relative(manifest_path),
        "source_manifest_sha256": _sha256(manifest_path),
        "source_core_summary": _repo_relative(core_summary_path)
        if core_summary_path and core_summary_path.exists()
        else None,
        "source_core_summary_sha256": _sha256(core_summary_path)
        if core_summary_path and core_summary_path.exists()
        else None,
        "source_coverage_report": _repo_relative(coverage_path)
        if coverage_path and coverage_path.exists()
        else None,
        "source_coverage_report_sha256": _sha256(coverage_path)
        if coverage_path and coverage_path.exists()
        else None,
        "fixture_policy": {
            "physical_layout": "SDTMIG version + target domain scenario directories",
            "generic_fixture_reuse": True,
            "rule_specific_fixture_supported": True,
            "rule_specific_fixture_root": "tests/fixtures/sdtm_cross_domain/rules",
            "disposition_supported": True,
        },
        "validation": {
            "manifest_core_ids": manifest_core_ids,
            "index_core_ids": index_core_ids,
            "missing_from_index": sorted(set(manifest_core_ids) - set(index_core_ids)),
            "not_in_manifest": sorted(set(index_core_ids) - set(manifest_core_ids)),
            "completeness": manifest_core_ids == index_core_ids,
            "manifest_evidence_rows": len(manifest.get("evidence_rows", [])),
            "manifest_unmapped_evidence_rows": len(
                manifest.get("unmapped_evidence_rows", [])
            ),
            "manifest_total_evidence_rows": len(manifest.get("evidence_rows", []))
            + len(manifest.get("unmapped_evidence_rows", [])),
            "index_entries": sum(len(entries) for entries in grouped.values()),
        },
        "core_ids": {
            core_id: {
                "rules_revision": manifest["rules_revision"],
                "entries": entries,
            }
            for core_id, entries in sorted(grouped.items())
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--core-summary", type=Path, default=DEFAULT_CORE_SUMMARY)
    parser.add_argument("--coverage", type=Path, default=DEFAULT_COVERAGE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if the generated index is not complete",
    )
    args = parser.parse_args()
    result = build_index(
        args.manifest.resolve(),
        args.output.resolve(),
        args.core_summary.resolve(),
        args.coverage.resolve(),
    )
    if args.check and not result["validation"]["completeness"]:
        print(json.dumps(result["validation"], ensure_ascii=False))
        raise SystemExit(1)
    args.output.resolve().write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "unique_core_ids": len(result["core_ids"]),
                "index_entries": result["validation"]["index_entries"],
                "completeness": result["validation"]["completeness"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
