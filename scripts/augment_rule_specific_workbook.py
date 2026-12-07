"""Augment a staging candidate workbook with explicit rule-specific targets.

The source workbook and active resources remain untouched.  The augmentation
is driven by a rule-specific fixture manifest whose expected context is
already independently declared and read-back verified; it does not inspect
resolver output or alter the rules engine.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]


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


def augment(
    *, workbook_path: Path, fixture_manifest_path: Path, output_path: Path
) -> dict[str, object]:
    workbook_path = workbook_path.resolve()
    fixture_manifest_path = fixture_manifest_path.resolve()
    output_path = output_path.resolve()
    resources = (ROOT / "resources").resolve()
    if output_path == resources or resources in output_path.parents:
        raise ValueError(f"Augmented workbook must not write active resources: {output_path}")
    manifest = json.loads(fixture_manifest_path.read_text(encoding="utf-8"))
    scenarios = manifest.get("scenarios") or []
    if not scenarios:
        raise ValueError("Rule-specific fixture manifest has no scenarios.")
    workbook = load_workbook(workbook_path)
    try:
        if "单域建议" not in workbook.sheetnames:
            raise ValueError("Workbook is missing 单域建议 sheet.")
        sheet = workbook["单域建议"]
        existing = {
            (str(row[1].value or "").strip(), str(row[2].value or "").strip().upper())
            for row in sheet.iter_rows(min_row=6)
        }
        added: list[dict[str, object]] = []
        for scenario in scenarios:
            version = str(scenario.get("sdtmig_version") or "").strip()
            target = str(scenario.get("target_domain") or "").strip().upper()
            context = [
                str(value).strip().upper()
                for value in scenario.get("expected_context_domains", [])
                if str(value).strip()
            ]
            if not version or not target or not context:
                raise ValueError(f"Incomplete rule-specific scenario: {scenario}")
            if (version, target) in existing:
                continue
            row_number = sheet.max_row + 1
            values = [
                None,
                version,
                target,
                "RULE-SPECIFIC",
                ", ".join(context),
                "",
                ", ".join(context),
                "否",
                "否",
                len(context),
                0,
            ]
            for column, value in enumerate(values, start=1):
                sheet.cell(row_number, column, value)
            existing.add((version, target))
            added.append(
                {
                    "sdtmig_version": version,
                    "target_domain": target,
                    "context_domains": context,
                    "source_scenario_id": scenario.get("scenario_id"),
                }
            )

        source_sheet = workbook["说明与来源"] if "说明与来源" in workbook.sheetnames else None
        if source_sheet is not None:
            start = source_sheet.max_row + 2
            source_sheet.cell(start, 2, "规则特定目标补充")
            rows = [
                ("fixture manifest", _relative(fixture_manifest_path), _sha256(fixture_manifest_path)),
                ("source pipeline", "rule-specific fixture manifest → staging workbook", "no active promotion"),
                ("added rows", len(added), json.dumps(added, ensure_ascii=False, sort_keys=True)),
            ]
            for offset, (label, value, source) in enumerate(rows, start=1):
                source_sheet.cell(start + offset, 2, label)
                source_sheet.cell(start + offset, 3, value)
                source_sheet.cell(start + offset, 4, source)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(output_path)
    finally:
        workbook.close()
    reopened = load_workbook(output_path, read_only=True, data_only=True)
    try:
        rows = [
            (str(row[1] or "").strip(), str(row[2] or "").strip().upper())
            for row in reopened["单域建议"].iter_rows(min_row=6, values_only=True)
        ]
    finally:
        reopened.close()
    expected_pairs = {
        (str(item.get("sdtmig_version")), str(item.get("target_domain")).upper())
        for item in added
    }
    actual_pairs = {pair for pair in rows if pair in expected_pairs}
    if actual_pairs != expected_pairs:
        raise ValueError("Augmented workbook read-back did not retain all rule-specific rows.")
    return {
        "output": _relative(output_path),
        "fixture_manifest": _relative(fixture_manifest_path),
        "fixture_manifest_sha256": _sha256(fixture_manifest_path),
        "added_rows": added,
        "readback_status": "PASS",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--fixture-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(augment(workbook_path=args.workbook, fixture_manifest_path=args.fixture_manifest, output_path=args.output), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
