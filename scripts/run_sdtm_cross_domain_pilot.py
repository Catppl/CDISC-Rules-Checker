"""Run the fixed-data dependency-selection pilot against the real CORE SQL engine."""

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


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _paths_by_domain(scenario_dir: Path) -> dict[str, Path]:
    return {
        dataset_domain(path.name): path
        for path in sorted(scenario_dir.glob("*.xpt"))
        if dataset_domain(path.name)
    }


def _actual_context(
    preview: Any,
    paths_by_domain: dict[str, Path],
    target: str,
) -> list[str]:
    return sorted(
        domain
        for domain in preview.related
        if domain != target and domain in paths_by_domain
    )


def _issue_identity(result: Any, target: str) -> list[dict[str, Any]]:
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


def _observed_core_ids(result: Any, core_ids: list[str], target: str) -> dict[str, Any]:
    by_id = {outcome.core_id: outcome for outcome in result.outcomes}
    observed: dict[str, Any] = {}
    for core_id in core_ids:
        outcome = by_id.get(core_id)
        observed[core_id] = {
            "status": outcome.status.value if outcome else None,
            "skip_reason": outcome.skip_reason if outcome else None,
            "target_issues": [
                issue
                for issue in _issue_identity(result, target)
                if issue["core_id"] == core_id
            ],
        }
    return observed


def _run_scope(
    *,
    engine: CoreSqlEngineAdapter,
    stager: DatasetStager,
    scenario: dict[str, Any],
    scenario_dir: Path,
    scope: str,
    input_domains: list[str],
    expected_core_ids: list[str],
) -> dict[str, Any]:
    target = scenario["target_domain"]
    paths_by_domain = _paths_by_domain(scenario_dir)
    paths = tuple(paths_by_domain[domain] for domain in input_domains)
    request = ValidationRequest(
        source_path=scenario_dir,
        standard_version=scenario["sdtmig_version"],
        domain=target if scope != "full-study" else "",
        single_domain=scope != "full-study",
        selected_dataset_paths=paths,
        available_domains=tuple(sorted(paths_by_domain)),
    )
    cancellation = CancellationToken()
    started = time.monotonic()
    job = stager.prepare(request, cancellation)
    try:
        result = engine.validate(job, cancellation, lambda *_: None)
        elapsed = time.monotonic() - started
        return {
            "scope": scope,
            "input_domains": input_domains,
            "input_files": [path.name for path in paths],
            "input_sha256": {path.name: _sha256(path) for path in paths},
            "run_id": job.run_id,
            "run_dir": str(job.run_dir),
            "elapsed_seconds": round(elapsed, 3),
            "status": result.status.value,
            "native_report_paths": [str(path) for path in result.native_report_paths],
            "engine_version": result.engine_version,
            "core_outcomes": _observed_core_ids(result, expected_core_ids, target),
            "target_issues": _issue_identity(result, target),
            "native_statuses": {
                outcome.core_id: {
                    "status": outcome.status.value,
                    "skip_reason": outcome.skip_reason,
                }
                for outcome in result.outcomes
                if outcome.core_id in expected_core_ids
            },
        }
    except CoreEngineError as error:
        elapsed = time.monotonic() - started
        return {
            "scope": scope,
            "input_domains": input_domains,
            "input_files": [path.name for path in paths],
            "input_sha256": {path.name: _sha256(path) for path in paths},
            "run_id": job.run_id,
            "run_dir": str(job.run_dir),
            "elapsed_seconds": round(elapsed, 3),
            "status": "ENGINE_ERROR",
            "error": str(error),
            "stderr": str(job.logs_dir / "core-stderr.log"),
        }


def _run_scenario(
    *,
    engine: CoreSqlEngineAdapter,
    stager: DatasetStager,
    catalog: DependencyCatalog,
    python: Path,
    root: Path,
    scenario: dict[str, Any],
) -> dict[str, Any]:
    scenario_dir = root / scenario["scenario_id"]
    paths_by_domain = _paths_by_domain(scenario_dir)
    target = scenario["target_domain"]
    expected_context = list(scenario["expected_context_domains"])
    expected_core_ids = sorted(
        {
            core_id
            for ref in scenario.get("evidence_refs", [])
            for core_id in ref.get("core_ids", [])
        }
    )
    preview = resolve_preview(
        scenario_dir,
        scenario["sdtmig_version"],
        target,
        catalog,
        catalog.revision,
        relationship_reader(python),
    )
    actual_context = _actual_context(preview, paths_by_domain, target)
    expected_available = sorted(set(expected_context) & set(paths_by_domain))
    selection_status = "PASS" if actual_context == expected_available else "FAIL"
    result: dict[str, Any] = {
        "scenario_id": scenario["scenario_id"],
        "sdtmig_version": scenario["sdtmig_version"],
        "target_domain": target,
        "expected_context_domains": expected_context,
        "expected_available_context_domains": expected_available,
        "actual_resolver_context_domains": actual_context,
        "resolver_warnings": list(preview.warnings),
        "selection_status": selection_status,
        "expected_core_ids": expected_core_ids,
        "scopes": [],
    }
    if scenario.get("selection_only"):
        result["comparison_status"] = selection_status
        return result

    scope_inputs = {
        "target-only": [target],
        "mapped-context": [target, *expected_available],
        "full-study": sorted(paths_by_domain),
    }
    for scope, input_domains in scope_inputs.items():
        result["scopes"].append(
            _run_scope(
                engine=engine,
                stager=stager,
                scenario=scenario,
                scenario_dir=scenario_dir,
                scope=scope,
                input_domains=input_domains,
                expected_core_ids=expected_core_ids,
            )
        )
    mapped = next(
        item for item in result["scopes"] if item["scope"] == "mapped-context"
    )
    full = next(item for item in result["scopes"] if item["scope"] == "full-study")
    if mapped.get("status") == "ENGINE_ERROR" or full.get("status") == "ENGINE_ERROR":
        result["comparison_status"] = "BLOCKED_ENGINE_ERROR"
    elif mapped.get("core_outcomes") == full.get("core_outcomes"):
        result["comparison_status"] = "PASS"
    else:
        result["comparison_status"] = "FAIL_MAPPED_FULL_TARGET_DIFFERENCE"
    return result


def run(
    manifest_path: Path, output_path: Path, core_root: Path, core_python: Path
) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = manifest_path.parent
    catalog = DependencyCatalog.load()
    if catalog.revision != manifest["rules_revision"]:
        raise RuntimeError(
            "Pilot manifest and bundled dependency catalog revisions differ."
        )
    rules_cache = (
        Path(__file__).resolve().parents[1] / "vendor/core/resources/cache/rules.pkl"
    )
    engine = CoreSqlEngineAdapter(
        CoreSqlEngineConfig(
            core_python,
            core_root / "core.py",
            rules_source="verisianHQ/cdisc-rules-engine",
            rules_revision=catalog.revision,
            rules_sha256=_sha256(rules_cache),
        )
    )
    probe = engine.probe()
    stager = DatasetStager(output_path.parent / f"{output_path.stem}-runs")
    results = []
    for scenario in manifest["scenarios"]:
        results.append(
            _run_scenario(
                engine=engine,
                stager=stager,
                catalog=catalog,
                python=core_python,
                root=root,
                scenario=scenario,
            )
        )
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
                bool(item.get("scopes")) and item.get("comparison_status") == "PASS"
                for item in results
            ),
            "mapping_only_entries": sum(not item.get("scopes") for item in results),
            "mapping_only_pass": sum(
                not item.get("scopes") and item.get("comparison_status") == "PASS"
                for item in results
            ),
            "blocked": sum(
                item.get("comparison_status", "").startswith("BLOCKED")
                for item in results
            ),
            "failed": sum(
                item.get("comparison_status", "").startswith("FAIL") for item in results
            ),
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
        # Keep the venv launcher symlink intact; resolve() would point at the
        # base interpreter and lose the CORE runtime's site-packages.
        args.core_python.absolute(),
    )
    print(json.dumps(output["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
