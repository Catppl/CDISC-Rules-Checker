"""Run the global corpus through target-only, mapped-context and full-study scopes."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

from cdisc_rules_checker.domain_validation import (
    DependencyCatalog,
    dataset_domain,
    relationship_reader,
    resolve_preview,
)
from cdisc_rules_checker.engines import (
    CancellationToken,
    CoreEngineError,
    CoreSqlEngineAdapter,
    CoreSqlEngineConfig,
)
from cdisc_rules_checker.models import ValidationRequest
from cdisc_rules_checker.staging import DatasetStager


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def paths_by_domain(folder: Path) -> dict[str, Path]:
    return {
        dataset_domain(path.name): path
        for path in sorted(folder.glob("*.xpt"))
        if dataset_domain(path.name)
    }


def issue_identity(result: Any, target: str) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    for outcome in result.outcomes:
        for issue in outcome.issues:
            if result.request.reported_domain(issue.dataset) != target:
                continue
            issues.append(
                {
                    "core_id": outcome.core_id,
                    "status": outcome.status.value,
                    "dataset": issue.dataset,
                    "row": issue.row,
                    "usubjid": issue.usubjid,
                    "variables": list(issue.variables),
                    "values": list(issue.values),
                }
            )
    return sorted(
        issues,
        key=lambda item: (
            item["core_id"],
            item["dataset"],
            item["row"],
            item["usubjid"],
        ),
    )


def observed(result: Any, core_ids: list[str], target: str) -> dict[str, Any]:
    by_id = {outcome.core_id: outcome for outcome in result.outcomes}
    issues = issue_identity(result, target)
    return {
        core_id: {
            "status": by_id[core_id].status.value if core_id in by_id else None,
            "skip_reason": by_id[core_id].skip_reason if core_id in by_id else None,
            "target_issues": [issue for issue in issues if issue["core_id"] == core_id],
        }
        for core_id in core_ids
    }


def run_scope(
    *,
    engine: CoreSqlEngineAdapter,
    stager: DatasetStager,
    scenario: dict[str, Any],
    folder: Path,
    scope: str,
    domains: list[str],
    core_ids: list[str],
) -> dict[str, Any]:
    target = scenario["target_domain"]
    paths = paths_by_domain(folder)
    selected = [paths[domain] for domain in domains]
    request = ValidationRequest(
        source_path=folder,
        standard_version=scenario["sdtmig_version"],
        domain=target if scope != "full-study" else "",
        single_domain=scope != "full-study",
        selected_dataset_paths=tuple(selected),
        available_domains=tuple(sorted(paths)),
    )
    started = time.monotonic()
    job = stager.prepare(request, CancellationToken())
    try:
        result = engine.validate(job, CancellationToken(), lambda *_: None)
        return {
            "scope": scope,
            "input_domains": domains,
            "input_files": [path.name for path in selected],
            "input_sha256": {path.name: sha256(path) for path in selected},
            "run_id": job.run_id,
            "run_dir": str(job.run_dir),
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "status": result.status.value,
            "native_report_paths": [str(path) for path in result.native_report_paths],
            "engine_version": result.engine_version,
            "core_outcomes": observed(result, core_ids, target),
            "target_issues": issue_identity(result, target),
            "native_statuses": {
                outcome.core_id: {
                    "status": outcome.status.value,
                    "skip_reason": outcome.skip_reason,
                }
                for outcome in result.outcomes
                if outcome.core_id in core_ids
            },
        }
    except CoreEngineError as error:
        return {
            "scope": scope,
            "input_domains": domains,
            "input_files": [path.name for path in selected],
            "input_sha256": {path.name: sha256(path) for path in selected},
            "run_id": job.run_id,
            "run_dir": str(job.run_dir),
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "status": "ENGINE_ERROR",
            "error": str(error),
            "stderr": str(job.logs_dir / "core-stderr.log"),
        }


def compare_target_behavior(
    mapped: dict[str, Any], full: dict[str, Any], core_ids: list[str]
) -> tuple[str, list[str]]:
    if mapped.get("status") == "ENGINE_ERROR" or full.get("status") == "ENGINE_ERROR":
        return "BLOCKED_ENGINE_ERROR", []
    reason_differences: list[str] = []
    for core_id in core_ids:
        left = mapped.get("core_outcomes", {}).get(core_id, {})
        right = full.get("core_outcomes", {}).get(core_id, {})
        if left.get("status") != right.get("status") or left.get(
            "target_issues"
        ) != right.get("target_issues"):
            return "FAIL_MAPPED_FULL_TARGET_DIFFERENCE", reason_differences
        if left.get("skip_reason") != right.get("skip_reason"):
            reason_differences.append(core_id)
    return (
        "PASS" if not reason_differences else "PASS_WITH_NATIVE_REASON_DIFFERENCE",
        reason_differences,
    )


def run(
    manifest_path: Path, output_path: Path, core_root: Path, core_python: Path
) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = manifest_path.parent
    catalog = DependencyCatalog.load()
    if catalog.revision != manifest["rules_revision"]:
        raise RuntimeError("manifest and bundled dependency catalog revisions differ")
    rules_cache = (
        Path(__file__).resolve().parents[1] / "vendor/core/resources/cache/rules.pkl"
    )
    engine = CoreSqlEngineAdapter(
        CoreSqlEngineConfig(
            core_python,
            core_root / "core.py",
            rules_source="verisianHQ/cdisc-rules-engine",
            rules_revision=catalog.revision,
            rules_sha256=sha256(rules_cache),
        )
    )
    probe = engine.probe()
    stager = DatasetStager(output_path.parent / f"{output_path.stem}-runs")
    reader = relationship_reader(core_python)
    results: list[dict[str, Any]] = []
    for scenario in manifest["scenarios"]:
        folder = root / scenario["scenario_id"]
        paths = paths_by_domain(folder)
        expected = sorted(set(scenario["expected_context_domains"]) & set(paths))
        preview = resolve_preview(
            folder,
            scenario["sdtmig_version"],
            scenario["target_domain"],
            catalog,
            catalog.revision,
            reader,
        )
        actual = sorted(
            domain
            for domain in preview.related
            if domain != scenario["target_domain"] and domain in paths
        )
        core_ids = sorted(set(scenario.get("expected_core_ids", [])))
        item: dict[str, Any] = {
            "scenario_id": scenario["scenario_id"],
            "sdtmig_version": scenario["sdtmig_version"],
            "target_domain": scenario["target_domain"],
            "target_domain_pattern": scenario["target_domain_pattern"],
            "expected_context_domains": expected,
            "actual_resolver_context_domains": actual,
            "resolver_warnings": list(preview.warnings),
            "selection_status": "PASS" if actual == expected else "FAIL",
            "expected_core_ids": core_ids,
            "evidence_refs": scenario.get("evidence_refs", []),
            "scopes": [],
        }
        if item["selection_status"] != "PASS":
            item["comparison_status"] = "BLOCKED_SELECTION_MISMATCH"
            results.append(item)
            continue
        scope_inputs = {
            "target-only": [scenario["target_domain"]],
            "mapped-context": [scenario["target_domain"], *expected],
            "full-study": sorted(paths),
        }
        for scope, domains in scope_inputs.items():
            item["scopes"].append(
                run_scope(
                    engine=engine,
                    stager=stager,
                    scenario=scenario,
                    folder=folder,
                    scope=scope,
                    domains=domains,
                    core_ids=core_ids,
                )
            )
        mapped = next(
            scope for scope in item["scopes"] if scope["scope"] == "mapped-context"
        )
        full = next(scope for scope in item["scopes"] if scope["scope"] == "full-study")
        status, reason_differences = compare_target_behavior(mapped, full, core_ids)
        item["comparison_status"] = status
        item["native_reason_difference_core_ids"] = reason_differences
        results.append(item)
    output = {
        "manifest": str(manifest_path),
        "commit_sha": os.popen("git rev-parse HEAD").read().strip(),
        "rules_revision": catalog.revision,
        "engine_probe": probe,
        "results": results,
        "summary": {
            "scenario_entries": len(results),
            "selection_pass": sum(
                item["selection_status"] == "PASS" for item in results
            ),
            "scope_comparison_entries": sum(
                bool(item.get("scopes")) for item in results
            ),
            "mapped_full_pass": sum(
                item.get("comparison_status", "").startswith("PASS") for item in results
            ),
            "mapped_full_exact_pass": sum(
                item.get("comparison_status") == "PASS" for item in results
            ),
            "mapped_full_native_reason_difference": sum(
                item.get("comparison_status") == "PASS_WITH_NATIVE_REASON_DIFFERENCE"
                for item in results
            ),
            "blocked": sum(
                item.get("comparison_status", "").startswith("BLOCKED")
                for item in results
            ),
            "failed": sum(
                item.get("comparison_status", "").startswith("FAIL") for item in results
            ),
            "sas7bdat": "BLOCKED: no legal writer or reviewed fixture",
        },
    }
    output_path.write_text(
        json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--core-root", type=Path, required=True)
    parser.add_argument("--core-python", type=Path, required=True)
    args = parser.parse_args()
    output = run(
        args.manifest.resolve(),
        args.output.resolve(),
        args.core_root.resolve(),
        args.core_python.absolute(),
    )
    print(json.dumps(output["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
