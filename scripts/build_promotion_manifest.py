"""Build the explicit atomic-promotion release contract in staging."""

from __future__ import annotations

import argparse
import json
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
        raise ValueError(f"Promotion manifest must be staged: {resolved}")


def _artifact(
    *,
    role: str,
    source: Path,
    destination: str,
    revision: str,
    required: bool = True,
) -> dict[str, Any]:
    if required and not source.is_file():
        raise ValueError(f"Required promotion source is missing: {source}")
    return {
        "role": role,
        "artifact_revision": revision,
        "source": _relative(source),
        "destination": destination,
        "sha256": sha256_file(source) if source.is_file() else None,
        "required": required,
    }


def build(
    *,
    rules_revision: str,
    stage_root: Path,
    output_path: Path,
    promotion_gate: dict[str, Any],
    expected_active_revision: str | None = None,
) -> dict[str, Any]:
    _assert_staging(output_path)
    stage_root = stage_root.resolve()
    output_path = output_path.resolve()
    revision = str(rules_revision).strip()
    if not revision:
        raise ValueError("rules_revision is required.")
    gate_status = str(promotion_gate.get("status") or "BLOCKED")
    gate_blockers = list(promotion_gate.get("blockers") or [])
    comparison_dir = stage_root / "60-comparison"
    inputs_dir = stage_root / "00-inputs"
    workbook_dir = stage_root / "10-workbook"
    excel_dir = stage_root / "20-excel-chain"
    full_dir = stage_root / "30-full-study-chain"
    workbook = workbook_dir / "SDTMIG_CrossDomain_Rule_Evidence.augmented.xlsx"
    if not workbook.is_file():
        workbook = workbook_dir / "SDTMIG_CrossDomain_Rule_Evidence.candidate.xlsx"
    artifacts = [
        _artifact(
            role="active-workbook",
            source=workbook,
            destination="resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx",
            revision=revision,
        ),
        _artifact(
            role="active-dependency-json",
            source=excel_dir / "sdtm-domain-dependencies.json",
            destination="resources/sdtm-domain-dependencies.json",
            revision=revision,
        ),
        _artifact(
            role="active-core-catalog",
            source=inputs_dir / "core-rule-catalog.json",
            destination="resources/core-rule-catalog.json",
            revision=revision,
        ),
        _artifact(
            role="revision-rules-snapshot",
            source=inputs_dir / "rules-snapshot.json",
            destination=f"resources/rule-evidence/{revision}/rules-snapshot.json",
            revision=revision,
        ),
        _artifact(
            role="revision-classification",
            source=inputs_dir / "rules-classification.json",
            destination=f"resources/rule-evidence/{revision}/rules-classification.json",
            revision=revision,
        ),
        _artifact(
            role="expected-domain-inventory",
            source=inputs_dir / "expected-domain-inventory.json",
            destination=f"resources/rule-evidence/{revision}/expected-domain-inventory.json",
            revision=revision,
        ),
        _artifact(
            role="revision-workbook",
            source=workbook,
            destination=f"resources/rule-evidence/{revision}/SDTMIG_CrossDomain_Rule_Evidence.xlsx",
            revision=revision,
        ),
        _artifact(
            role="evidence-completeness-report",
            source=workbook_dir / "evidence-completeness.json",
            destination=f"resources/rule-evidence/{revision}/evidence-completeness.json",
            revision=revision,
        ),
        _artifact(
            role="revision-dependency-json",
            source=excel_dir / "sdtm-domain-dependencies.json",
            destination=f"resources/rule-evidence/{revision}/sdtm-domain-dependencies.json",
            revision=revision,
        ),
        _artifact(
            role="full-study-manifest",
            source=full_dir / "full-study-manifest.json",
            destination=f"resources/rule-evidence/{revision}/full-study-manifest.json",
            revision=revision,
        ),
        _artifact(
            role="revision-comparison-set",
            source=comparison_dir / "comparison-set.json",
            destination=f"resources/rule-evidence/{revision}/comparison-set.json",
            revision=revision,
        ),
        _artifact(
            role="revision-normalized-comparison",
            source=comparison_dir / "normalized-comparison.json",
            destination=f"resources/rule-evidence/{revision}/normalized-comparison.json",
            revision=revision,
        ),
        _artifact(
            role="core-index",
            source=comparison_dir / "core-index.json",
            destination=f"resources/rule-evidence/{revision}/core-index.json",
            revision=revision,
        ),
        _artifact(
            role="coverage",
            source=comparison_dir / "coverage.json",
            destination=f"resources/rule-evidence/{revision}/coverage.json",
            revision=revision,
        ),
        _artifact(
            role="regression-manifest",
            source=full_dir / "full-study-manifest.json",
            destination=f"resources/rule-evidence/{revision}/regression-manifest.json",
            revision=revision,
        ),
        _artifact(
            role="human-comparison-report",
            source=comparison_dir / "cross-domain-comparison.xlsx",
            destination=f"resources/rule-evidence/{revision}/cross-domain-comparison.xlsx",
            revision=revision,
        ),
    ]
    manifest = {
        "schema_version": 1,
        "promotion_id": f"{revision}-staging-release-contract",
        "rules_revision": revision,
        "source_staging_path": _relative(stage_root),
        "promotion_allowed": gate_status == "READY",
        "promotion_gate": {
            "status": gate_status,
            "blockers": gate_blockers,
        },
        "current_pointer": {
            "destination": "resources/rule-evidence/index.json",
            "expected_active_revision": expected_active_revision,
        },
        "artifacts": artifacts,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(output_path, manifest)
    return {
        "output": _relative(output_path),
        "rules_revision": revision,
        "artifact_count": len(artifacts),
        "promotion_allowed": manifest["promotion_allowed"],
        "promotion_gate": manifest["promotion_gate"],
        "manifest_sha256": sha256_file(output_path),
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rules-revision", required=True)
    parser.add_argument("--stage-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--promotion-gate", type=Path, required=True)
    parser.add_argument("--expected-active-revision")
    return parser


def main() -> int:
    args = _parser().parse_args()
    gate = json.loads(args.promotion_gate.read_text(encoding="utf-8"))
    print(
        json.dumps(
            build(
                rules_revision=args.rules_revision,
                stage_root=args.stage_root,
                output_path=args.output,
                promotion_gate=gate,
                expected_active_revision=args.expected_active_revision,
            ),
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
