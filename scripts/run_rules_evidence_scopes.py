"""Run target-only, Excel-mapped-context and rules-derived full-study scopes.

The runner joins two independently generated metadata chains only at execution:
the staged Excel dependency JSON selects mapped context, while the staged
full-study manifest selects the complete fixture.  The comparison set remains
the source of truth for which CORE IDs must be compared.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from run_sdtm_cross_domain_global import (
    paths_by_domain,
    run_scope,
)

from cdisc_rules_checker.domain_validation import (
    DependencyCatalog,
    relationship_reader,
    resolve_preview,
)
from cdisc_rules_checker.engines import CoreSqlEngineAdapter, CoreSqlEngineConfig
from cdisc_rules_checker.staging import DatasetStager


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def _load(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise TypeError(f"Expected JSON object: {path}")
    return payload


def _group_manifest_entries(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for entry in entries:
        fixture_path = str(entry.get("fixture_path") or "")
        key = (
            str(entry.get("sdtmig_version") or ""),
            str(entry.get("target_domain") or "").upper(),
            str(entry.get("scenario_id") or ""),
            fixture_path,
        )
        item = grouped.setdefault(
            key,
            {
                "sdtmig_version": key[0],
                "target_domain": key[1],
                "scenario_id": key[2],
                "fixture_path": fixture_path,
                "core_ids": set(),
                "statuses": set(),
            },
        )
        core_id = str(entry.get("core_id") or "").strip()
        if core_id:
            item["core_ids"].add(core_id)
        if entry.get("status"):
            item["statuses"].add(str(entry["status"]))
    result = []
    for item in grouped.values():
        result.append(
            {
                **item,
                "core_ids": sorted(item["core_ids"]),
                "statuses": sorted(item["statuses"]),
            }
        )
    return sorted(
        result,
        key=lambda item: (
            item["sdtmig_version"],
            item["target_domain"],
            item["scenario_id"],
            item["fixture_path"],
        ),
    )


def _mapped_domains(
    dependency: DependencyCatalog,
    version: str,
    target: str,
    available: set[str],
    *,
    fixture: Path | None = None,
    read_relationships: Any | None = None,
) -> list[str]:
    if fixture is not None and read_relationships is not None:
        preview = resolve_preview(
            fixture,
            version,
            target,
            dependency,
            dependency.revision,
            read_relationships,
        )
        return sorted({target, *preview.related} & available)
    entry = dependency.lookup(version, target, dependency.revision)
    related = entry.get("related", {}) if isinstance(entry, dict) else {}
    patterns = related.keys() if isinstance(related, dict) else related
    selected = {target}
    for pattern in patterns or ():
        pattern_text = str(pattern).upper()
        if pattern_text.endswith("--"):
            selected.update(
                domain
                for domain in available
                if domain.startswith(pattern_text[:-2])
            )
        elif pattern_text in available:
            selected.add(pattern_text)
    return sorted(selected & available)


def _compare_target_behavior(
    mapped: dict[str, Any], full: dict[str, Any], core_ids: list[str]
) -> tuple[str, list[str]]:
    """Compare target issue identity first; native status differences are explainable."""

    if mapped.get("status") == "ENGINE_ERROR" or full.get("status") == "ENGINE_ERROR":
        return "BLOCKED_ENGINE_ERROR", []
    reason_differences: list[str] = []
    for core_id in core_ids:
        left = mapped.get("core_outcomes", {}).get(core_id, {})
        right = full.get("core_outcomes", {}).get(core_id, {})
        left_identity = sorted(
            (
                issue.get("core_id"),
                issue.get("dataset"),
                issue.get("row"),
                issue.get("usubjid"),
            )
            for issue in left.get("target_issues", [])
        )
        right_identity = sorted(
            (
                issue.get("core_id"),
                issue.get("dataset"),
                issue.get("row"),
                issue.get("usubjid"),
            )
            for issue in right.get("target_issues", [])
        )
        if left_identity != right_identity:
            left_stable = sorted(
                (
                    issue.get("core_id"),
                    issue.get("dataset"),
                    issue.get("usubjid"),
                    tuple(issue.get("variables") or ()),
                    tuple(issue.get("values") or ()),
                )
                for issue in left.get("target_issues", [])
            )
            right_stable = sorted(
                (
                    issue.get("core_id"),
                    issue.get("dataset"),
                    issue.get("usubjid"),
                    tuple(issue.get("variables") or ()),
                    tuple(issue.get("values") or ()),
                )
                for issue in right.get("target_issues", [])
            )
            if left_stable == right_stable:
                reason_differences.append(core_id)
                continue
            return "FAIL_MAPPED_FULL_TARGET_DIFFERENCE", reason_differences
        if (left.get("status"), left.get("skip_reason")) != (
            right.get("status"),
            right.get("skip_reason"),
        ):
            reason_differences.append(core_id)
    return (
        "PASS_WITH_NATIVE_REASON_DIFFERENCE"
        if reason_differences
        else "PASS",
        reason_differences,
    )


def run_scopes(
    *,
    dependency_json: Path,
    full_study_manifest: Path,
    comparison_set: Path,
    output_path: Path,
    core_root: Path,
    core_python: Path,
    repo_root: Path = ROOT,
    runs_root: Path | None = None,
    limit: int | None = None,
    scenario_id: str | None = None,
) -> dict[str, Any]:
    dependency_payload = _load(dependency_json.resolve())
    manifest_payload = _load(full_study_manifest.resolve())
    comparison_payload = _load(comparison_set.resolve())
    revision = str(manifest_payload.get("rules_revision") or "").strip()
    if not revision or revision != str(dependency_payload.get("rules_revision") or ""):
        raise ValueError("dependency JSON and full-study manifest revisions differ")
    if revision != str(comparison_payload.get("rules_revision") or ""):
        raise ValueError("comparison set and full-study manifest revisions differ")
    dependency = DependencyCatalog(revision, dependency_payload.get("versions", {}))
    engine = CoreSqlEngineAdapter(
        CoreSqlEngineConfig(
            core_python.resolve(),
            core_root.resolve() / "core.py",
            rules_source="verisianHQ/cdisc-rules-engine",
            rules_revision=revision,
            rules_sha256=(manifest_payload.get("rules_cache_sha256") or ""),
        )
    )
    probe = engine.probe()
    stager = DatasetStager((runs_root or output_path.parent / "core-runs").resolve())
    read_relationships = relationship_reader(core_python.resolve())
    expected_keys = {
        (
            str(entry.get("sdtmig_version") or ""),
            str(entry.get("target_domain") or "").upper(),
            str(entry.get("core_id") or ""),
        )
        for entry in comparison_payload.get("entries", [])
    }
    results: list[dict[str, Any]] = []
    grouped = _group_manifest_entries(manifest_payload.get("entries", []))
    if scenario_id:
        grouped = [item for item in grouped if item["scenario_id"] == scenario_id]
    if limit is not None:
        grouped = grouped[: max(limit, 0)]
    for scenario in grouped:
        fixture_value = scenario["fixture_path"]
        fixture = (repo_root / fixture_value).resolve()
        item: dict[str, Any] = {
            "scenario_id": scenario["scenario_id"],
            "sdtmig_version": scenario["sdtmig_version"],
            "target_domain": scenario["target_domain"],
            "fixture_path": _relative(fixture, repo_root),
            "fixture_type": "generic",
            "core_ids": scenario["core_ids"],
            "manifest_statuses": scenario["statuses"],
            "source_pipeline": {
                "mapped_context": "excel-mapped-context",
                "full_study": "rules-derived-full-study",
            },
            "scopes": [],
        }
        if not fixture.is_dir():
            item.update(
                {
                    "comparison_status": "BLOCKED_FIXTURE_MISSING",
                    "reason": f"Fixture directory does not exist: {fixture}",
                }
            )
            results.append(item)
            continue
        paths = paths_by_domain(fixture)
        available = set(paths)
        target = scenario["target_domain"]
        if target not in available:
            item.update(
                {
                    "comparison_status": "BLOCKED_TARGET_MISSING",
                    "reason": f"Target domain {target} is missing from fixture.",
                }
            )
            results.append(item)
            continue
        mapped_domains = _mapped_domains(
            dependency,
            scenario["sdtmig_version"],
            target,
            available,
            fixture=fixture,
            read_relationships=read_relationships,
        )
        full_domains = sorted(available)
        scope_inputs = {
            "target-only": [target],
            "mapped-context": mapped_domains,
            "full-study": full_domains,
        }
        for scope, domains in scope_inputs.items():
            item["scopes"].append(
                run_scope(
                    engine=engine,
                    stager=stager,
                    scenario=scenario,
                    folder=fixture,
                    scope=scope,
                    domains=domains,
                    core_ids=scenario["core_ids"],
                )
            )
        mapped = next(scope for scope in item["scopes"] if scope["scope"] == "mapped-context")
        full = next(scope for scope in item["scopes"] if scope["scope"] == "full-study")
        status, reason_differences = _compare_target_behavior(
            mapped, full, scenario["core_ids"]
        )
        item["mapped_context_domains"] = mapped_domains
        item["full_study_domains"] = full_domains
        item["comparison_status"] = status
        item["native_reason_difference_core_ids"] = reason_differences
        results.append(item)

    observed_keys = {
        (item["sdtmig_version"], item["target_domain"], core_id)
        for item in results
        for core_id in item.get("core_ids", [])
    }
    uncovered = sorted(expected_keys - observed_keys)
    output = {
        "schema_version": 1,
        "rules_revision": revision,
        "source_pipeline": "rules-evidence-three-scope-runner",
        "dependency_json": _relative(dependency_json, repo_root),
        "dependency_json_sha256": sha256(dependency_json),
        "full_study_manifest": _relative(full_study_manifest, repo_root),
        "full_study_manifest_sha256": sha256(full_study_manifest),
        "comparison_set": _relative(comparison_set, repo_root),
        "comparison_set_sha256": sha256(comparison_set),
        "commit_sha": os.popen("git rev-parse HEAD").read().strip(),
        "engine_probe": probe,
        "results": results,
        "uncovered_comparison_keys": [list(key) for key in uncovered],
        "summary": {
            "scenario_entries": len(results),
            "scope_comparison_entries": sum(bool(item.get("scopes")) for item in results),
            "mapped_full_pass": sum(
                str(item.get("comparison_status", "")).startswith("PASS")
                for item in results
            ),
            "blocked": sum(
                str(item.get("comparison_status", "")).startswith("BLOCKED")
                for item in results
            ),
            "failed": sum(
                str(item.get("comparison_status", "")).startswith("FAIL")
                for item in results
            ),
            "uncovered": len(uncovered),
            "comparison_expected_keys": len(expected_keys),
        },
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dependency-json", type=Path, required=True)
    parser.add_argument("--full-study-manifest", type=Path, required=True)
    parser.add_argument("--comparison-set", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--core-root", type=Path, required=True)
    parser.add_argument("--core-python", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument("--runs-root", type=Path)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--scenario-id")
    args = parser.parse_args()
    result = run_scopes(
        dependency_json=args.dependency_json,
        full_study_manifest=args.full_study_manifest,
        comparison_set=args.comparison_set,
        output_path=args.output,
        core_root=args.core_root,
        core_python=args.core_python,
        repo_root=args.repo_root,
        runs_root=args.runs_root,
        limit=args.limit,
        scenario_id=args.scenario_id,
    )
    print(json.dumps(result["summary"], ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
