"""Build a post-run CORE ID index for the rules-derived full-study chain."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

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
        raise ValueError(
            f"CORE index output must not write active resources: {resolved}"
        )


def _actual_for(
    actual: dict[str, Any], scenario_id: str, core_id: str
) -> dict[str, Any]:
    scenario = next(
        (
            item
            for item in actual.get("results", [])
            if item.get("scenario_id") == scenario_id
        ),
        {},
    )
    scopes: dict[str, Any] = {}
    for scope in scenario.get("scopes", []):
        outcome = (scope.get("core_outcomes") or {}).get(core_id, {})
        scopes[scope.get("scope", "")] = {
            "status": outcome.get("status"),
            "reason": outcome.get("skip_reason") or outcome.get("reason"),
            "target_issues": outcome.get("target_issues", []),
        }
    return {"scenario_id": scenario_id, "scopes": scopes}


def _comparison_for(
    comparison: dict[str, Any], version: str, target: str, core_id: str
) -> dict[str, Any]:
    for entry in comparison.get("entries", []):
        if (
            entry.get("sdtmig_version") == version
            and entry.get("target_domain") == target
            and entry.get("core_id") == core_id
        ):
            return {
                "status": entry.get("comparison_status"),
                "reason": entry.get("comparison_reason"),
            }
    return {"status": "UNCOVERED", "reason": "No normalized comparison entry."}


def _post_run_state(status: str) -> str:
    return {
        "MATCH": "VALIDATED",
        "EXPECTED_CONTEXT_DIFFERENCE": "VALIDATED_WITH_NATIVE_DIFFERENCE",
        "DIFFERENCE": "DIFFERENCE",
        "BLOCKED": "BLOCKED",
        "UNCOVERED": "UNCOVERED",
    }.get(status, "NOT_RUN")


def build_post_run_index(
    *,
    manifest_path: Path,
    actual_results_path: Path,
    comparison_path: Path,
    output_path: Path,
) -> dict[str, Any]:
    _assert_staging(output_path)
    manifest_path = manifest_path.resolve()
    actual_results_path = actual_results_path.resolve()
    comparison_path = comparison_path.resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    actual = json.loads(actual_results_path.read_text(encoding="utf-8"))
    comparison = json.loads(comparison_path.read_text(encoding="utf-8"))
    revision = manifest.get("rules_revision")
    if revision != actual.get("rules_revision") or revision != comparison.get(
        "rules_revision"
    ):
        raise ValueError(
            "Full-study manifest, actual results and comparison revisions do not match."
        )
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in manifest.get("entries", []):
        core_id = str(entry.get("core_id") or "").strip()
        if not core_id:
            continue
        scenario_id = (
            entry.get("scenario_id")
            or f"F-{entry['sdtmig_version']}-{entry['target_domain']}"
        )
        grouped[core_id].append(
            {
                "core_id": core_id,
                "rules_revision": revision,
                "sdtmig_version": entry.get("sdtmig_version"),
                "target_domain": entry.get("target_domain"),
                "scenario_id": scenario_id,
                "related_domains": entry.get("related_domains_from_rules", []),
                "fixture_type": entry.get("fixture_type"),
                "fixture_path": entry.get("fixture_path"),
                "fixture_declaration_status": entry.get("status"),
                "validation": {
                    "scope_results": _actual_for(actual, scenario_id, core_id),
                    "comparison": _comparison_for(
                        comparison,
                        entry.get("sdtmig_version", ""),
                        entry.get("target_domain", ""),
                        core_id,
                    ),
                },
            }
        )
        grouped[core_id][-1]["post_run_validation_state"] = _post_run_state(
            grouped[core_id][-1]["validation"]["comparison"]["status"]
        )
    for entries in grouped.values():
        entries.sort(
            key=lambda item: (
                item["sdtmig_version"],
                item["target_domain"],
                item["scenario_id"],
            )
        )
    payload = {
        "schema_version": 1,
        "index_type": "CORE ID logical validation index",
        "source_pipeline": "rules-derived-full-study",
        "rules_revision": revision,
        "source_full_study_manifest": _relative(manifest_path),
        "source_full_study_manifest_sha256": sha256_file(manifest_path),
        "source_actual_results": _relative(actual_results_path),
        "source_actual_results_sha256": sha256_file(actual_results_path),
        "source_comparison": _relative(comparison_path),
        "source_comparison_sha256": sha256_file(comparison_path),
        "core_ids": {
            core_id: {"rules_revision": revision, "entries": entries}
            for core_id, entries in sorted(grouped.items())
        },
        "validation": {
            "unique_core_ids": len(grouped),
            "index_entries": sum(len(entries) for entries in grouped.values()),
        },
    }
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(output_path, payload)
    return {
        "output": _relative(output_path),
        "rules_revision": revision,
        **payload["validation"],
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build a post-run rules-derived CORE ID index."
    )
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--actual-results", type=Path, required=True)
    parser.add_argument("--comparison", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    result = build_post_run_index(
        manifest_path=arguments.manifest,
        actual_results_path=arguments.actual_results,
        comparison_path=arguments.comparison,
        output_path=arguments.output,
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
