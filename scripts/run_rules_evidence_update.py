"""Run the rules-evidence staging pipeline without touching active resources.

The orchestrator stops before CORE comparison when actual results are not
provided.  Promotion remains an explicit, separately reviewed operation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from augment_rule_specific_workbook import augment as augment_rule_specific_workbook
from build_domain_dependencies import export as export_dependencies
from build_evidence_completeness_report import build as build_evidence_completeness
from build_promotion_manifest import build as build_promotion_manifest
from build_rules_derived_core_index import build_post_run_index
from build_rules_derived_coverage import build as build_coverage
from build_rules_derived_domain_inventory import build_expected_domain_inventory
from build_sdtm_cross_domain_comparison_set import build_comparison_set
from compare_sdtm_cross_domain_scopes import build_comparison
from generate_rules_derived_full_study import build_full_study_artifacts
from rules_evidence_workbook import build_candidate_workbook
from validate_rules_evidence_completeness import validate_completeness
from write_sdtm_cross_domain_comparison_xlsx import write_report


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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
            f"Rules-evidence staging path must not be resources: {resolved}"
        )


def _promotion_gate(
    *,
    candidate_result: dict[str, Any],
    completeness_result: dict[str, Any],
    comparison_result: dict[str, Any] | None,
) -> dict[str, Any]:
    blockers: list[str] = []
    if candidate_result.get("candidate_status") != "TRACEABILITY_READY":
        summary = candidate_result.get("summary") or {}
        blockers.append(
            "candidate workbook has "
            f"{summary.get('uncovered', 0)} UNCOVERED, "
            f"{summary.get('blocked', 0)} BLOCKED, "
            f"{summary.get('unresolved', 0)} UNRESOLVED evidence entries"
        )
    if not completeness_result.get("passed"):
        blockers.append("rules snapshot completeness gate did not pass")
    if comparison_result is None:
        blockers.append("real target-only/mapped-context/full-study comparison has not run")
    elif comparison_result.get("unexplained", 0):
        blockers.append(
            f"normalized comparison has {comparison_result['unexplained']} unexplained entries"
        )
    return {
        "status": "READY" if not blockers else "BLOCKED",
        "ready_for_promotion": not blockers,
        "blockers": blockers,
    }


def _run_snapshot(
    arguments: argparse.Namespace, snapshot: Path, classification: Path
) -> None:
    command = [
        sys.executable,
        str(ROOT / "scripts/generate_rules_snapshot.py"),
        "--cache-path",
        str(arguments.cache_path.resolve()),
        "--rules-revision",
        arguments.rules_revision,
        "--snapshot-output",
        str(snapshot),
        "--classification-output",
        str(classification),
    ]
    if arguments.rules_json:
        command.extend(["--rules-json", str(arguments.rules_json.resolve())])
    else:
        if not arguments.core_python or not arguments.core_script:
            raise ValueError(
                "--core-python and --core-script are required without --rules-json."
            )
        command.extend(
            [
                "--core-python",
                str(arguments.core_python),
                "--core-script",
                str(arguments.core_script),
            ]
        )
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode:
        raise RuntimeError(
            f"rules snapshot generation failed ({completed.returncode}):\n"
            f"{completed.stdout}\n{completed.stderr}"
        )


def run_staging(arguments: argparse.Namespace) -> dict[str, Any]:
    _assert_staging(arguments.work_root)
    stage = arguments.work_root.resolve() / arguments.rules_revision
    inputs = stage / "00-inputs"
    workbook_stage = stage / "10-workbook"
    excel_chain = stage / "20-excel-chain"
    full_chain = stage / "30-full-study-chain"
    comparison_stage = stage / "60-comparison"
    promotion_stage = stage / "90-promotion"
    for directory in (
        inputs,
        workbook_stage,
        excel_chain,
        full_chain,
        comparison_stage,
        promotion_stage,
    ):
        directory.mkdir(parents=True, exist_ok=True)

    snapshot = inputs / "rules-snapshot.json"
    classification = inputs / "rules-classification.json"
    _run_snapshot(arguments, snapshot, classification)
    catalog = inputs / "core-rule-catalog.json"
    catalog_command = [
        sys.executable,
        str(ROOT / "scripts/build_core_rule_catalog.py"),
        "--rules-snapshot",
        str(snapshot),
        "--rules-revision",
        arguments.rules_revision,
        "--output",
        str(catalog),
    ]
    snapshot_payload = json.loads(snapshot.read_text(encoding="utf-8"))
    for version in snapshot_payload.get("standard_versions", []):
        catalog_command.extend(["--standard-version", str(version)])
    subprocess.run(catalog_command, check=True, capture_output=True, text=True)

    candidate = workbook_stage / "SDTMIG_CrossDomain_Rule_Evidence.candidate.xlsx"
    candidate_result = build_candidate_workbook(
        previous_workbook=arguments.previous_workbook.resolve(),
        snapshot_path=snapshot,
        classification_path=classification,
        output_path=candidate,
        rules_revision=arguments.rules_revision,
        snapshot_sha256=_sha256(snapshot),
        classification_sha256=_sha256(classification),
        generator="scripts/run_rules_evidence_update.py",
        root=ROOT,
    )
    dependency_workbook = candidate
    augmentation_result = None
    rule_specific_manifest = getattr(arguments, "rule_specific_manifest", None)
    if rule_specific_manifest:
        augmented = workbook_stage / "SDTMIG_CrossDomain_Rule_Evidence.augmented.xlsx"
        augmentation_result = augment_rule_specific_workbook(
            workbook_path=candidate,
            fixture_manifest_path=rule_specific_manifest.resolve(),
            output_path=augmented,
        )
        dependency_workbook = augmented
    dependency = excel_chain / "sdtm-domain-dependencies.json"
    evidence_completeness = workbook_stage / "evidence-completeness.json"
    evidence_completeness_result = build_evidence_completeness(
        workbook_path=dependency_workbook,
        rules_revision=arguments.rules_revision,
        output_path=evidence_completeness,
    )
    dependency_result = export_dependencies(
        workbook_path=dependency_workbook,
        output_path=dependency,
        rules_revision=arguments.rules_revision,
        source_workbook_sha256=_sha256(dependency_workbook),
    )
    expected_inventory = inputs / "expected-domain-inventory.json"
    expected_inventory_result = build_expected_domain_inventory(
        cache_path=arguments.cache_path.resolve(),
        classification_path=classification,
        rules_revision=arguments.rules_revision,
        output_path=expected_inventory,
    )
    full_result = build_full_study_artifacts(
        snapshot_path=snapshot,
        classification_path=classification,
        fixture_recipes=arguments.fixture_recipes.resolve(),
        output_dir=full_chain,
        rule_specific_manifest_path=(
            rule_specific_manifest.resolve() if rule_specific_manifest else None
        ),
        expected_domain_inventory_path=expected_inventory,
    )
    comparison_set = comparison_stage / "comparison-set.json"
    comparison_set_result = build_comparison_set(
        snapshot_path=snapshot,
        classification_path=classification,
        output_path=comparison_set,
        domain_inventory_path=expected_inventory,
        fixture_manifest_path=full_chain / "full-study-manifest.json",
        rule_specific_manifest_path=(
            rule_specific_manifest.resolve() if rule_specific_manifest else None
        ),
    )
    gate = comparison_stage / "completeness-gate.json"
    gate_result = validate_completeness(
        snapshot_path=snapshot,
        classification_path=classification,
        comparison_set_path=comparison_set,
        output_path=gate,
    )

    result: dict[str, Any] = {
        "rules_revision": arguments.rules_revision,
        "stage": _relative(stage),
        "source_pipeline": "rules-evidence-staging-orchestrator",
        "artifacts": {
            "rules_snapshot": _relative(snapshot),
            "classification": _relative(classification),
            "expected_domain_inventory": _relative(expected_inventory),
            "catalog": _relative(catalog),
            "candidate_workbook": _relative(candidate),
            "augmented_workbook": (
                _relative(dependency_workbook)
                if dependency_workbook != candidate
                else None
            ),
            "evidence_completeness": _relative(evidence_completeness),
            "dependency_json": _relative(dependency),
            "full_study_universe": full_result["universe"],
            "full_study_manifest": full_result["manifest"],
            "comparison_set": _relative(comparison_set),
            "completeness_gate": _relative(gate),
        },
        "candidate_workbook": candidate_result,
        "rule_specific_augmentation": augmentation_result,
        "evidence_completeness": evidence_completeness_result,
        "dependency": dependency_result,
        "full_study": full_result,
        "expected_domain_inventory": expected_inventory_result,
        "comparison_set": comparison_set_result,
        "completeness": gate_result,
        "actual_results": None,
        "promotion": "NOT_STARTED",
        "promotion_gate": _promotion_gate(
            candidate_result=candidate_result,
            completeness_result=gate_result,
            comparison_result=None,
        ),
    }
    promotion_gate_path = promotion_stage / "promotion-gate.json"
    promotion_gate_path.write_text(
        json.dumps(result["promotion_gate"], ensure_ascii=False, indent=2, sort_keys=True)
        + "\n",
        encoding="utf-8",
    )
    result["artifacts"]["promotion_gate"] = _relative(promotion_gate_path)
    if arguments.actual_results:
        actual_results = arguments.actual_results.resolve()
        normalized = comparison_stage / "normalized-comparison.json"
        comparison_result = build_comparison(
            comparison_set_path=comparison_set,
            actual_results_path=actual_results,
            output_path=normalized,
        )
        core_index = comparison_stage / "core-index.json"
        index_result = build_post_run_index(
            manifest_path=full_chain / "full-study-manifest.json",
            actual_results_path=actual_results,
            comparison_path=normalized,
            output_path=core_index,
        )
        report = comparison_stage / "cross-domain-comparison.xlsx"
        report_result = write_report(comparison_path=normalized, output_path=report)
        coverage = comparison_stage / "coverage.json"
        coverage_result = build_coverage(
            manifest_path=full_chain / "full-study-manifest.json",
            comparison_path=normalized,
            output_path=coverage,
        )
        result["actual_results"] = {
            "source": _relative(actual_results),
            "normalized_comparison": comparison_result,
            "core_index": index_result,
            "human_report": report_result,
            "coverage": coverage_result,
        }
        result["promotion_gate"] = _promotion_gate(
            candidate_result=candidate_result,
            completeness_result=gate_result,
            comparison_result=comparison_result,
        )
        promotion_gate_path.write_text(
            json.dumps(result["promotion_gate"], ensure_ascii=False, indent=2, sort_keys=True)
            + "\n",
            encoding="utf-8",
        )
        pointer_path = ROOT / "resources/rule-evidence/index.json"
        expected_active_revision = None
        if pointer_path.is_file():
            pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
            expected_active_revision = pointer.get("active_revision")
        manifest_path = promotion_stage / "promotion-manifest.json"
        manifest_result = build_promotion_manifest(
            rules_revision=arguments.rules_revision,
            stage_root=stage,
            output_path=manifest_path,
            promotion_gate=result["promotion_gate"],
            expected_active_revision=expected_active_revision,
        )
        result["artifacts"]["promotion_manifest"] = _relative(manifest_path)
        result["promotion_manifest"] = manifest_result
    result_path = stage / "staging-result.json"
    result_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the rules-evidence staging pipeline."
    )
    parser.add_argument("--cache-path", type=Path, required=True)
    parser.add_argument("--rules-revision", required=True)
    parser.add_argument("--previous-workbook", type=Path, required=True)
    parser.add_argument("--fixture-recipes", type=Path, required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    parser.add_argument("--rules-json", type=Path)
    parser.add_argument("--core-python", type=Path)
    parser.add_argument("--core-script", type=Path)
    parser.add_argument("--actual-results", type=Path)
    parser.add_argument(
        "--rule-specific-manifest",
        type=Path,
        help="Optional read-back-verified rule-specific fixture manifest used only in staging.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    if not arguments.previous_workbook.is_file():
        raise SystemExit(
            f"Previous workbook was not found: {arguments.previous_workbook}"
        )
    if not arguments.fixture_recipes.exists():
        raise SystemExit(f"Fixture recipes were not found: {arguments.fixture_recipes}")
    result = run_staging(arguments)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
