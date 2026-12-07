"""Write a human-readable Excel view of normalized comparison results."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from openpyxl import Workbook, load_workbook

ROOT = Path(__file__).resolve().parents[1]


def _assert_staging(path: Path) -> None:
    resolved = path.resolve()
    resources = (ROOT / "resources").resolve()
    if resolved == resources or resources in resolved.parents:
        raise ValueError(
            f"Comparison report must not write active resources: {resolved}"
        )


def write_report(*, comparison_path: Path, output_path: Path) -> dict[str, object]:
    _assert_staging(output_path)
    comparison_path = comparison_path.resolve()
    payload = json.loads(comparison_path.read_text(encoding="utf-8"))
    workbook = Workbook()
    summary = workbook.active
    summary.title = "Summary"
    summary.append(["rules_revision", payload.get("rules_revision")])
    summary.append(["source_pipeline", payload.get("source_pipeline")])
    summary.append(["entries", len(payload.get("entries", []))])
    summary.append(["unexplained", payload.get("unexplained", 0)])
    summary.append([])
    summary.append(["status", "count"])
    for status, count in sorted((payload.get("summary") or {}).items()):
        summary.append([status, count])
    sheet = workbook.create_sheet("Comparison")
    headers = [
        "SDTMIG version",
        "target domain",
        "CORE ID",
        "scenario ID",
        "classification",
        "comparison status",
        "comparison reason",
        "target-only status",
        "mapped-context status",
        "full-study status",
        "mapped/full target issue identity",
    ]
    sheet.append(headers)
    for entry in payload.get("entries", []):
        actual = entry.get("actual") or {}
        mapped = actual.get("mapped-context") or {}
        full = actual.get("full-study") or {}
        sheet.append(
            [
                entry.get("sdtmig_version"),
                entry.get("target_domain"),
                entry.get("core_id"),
                entry.get("scenario_id"),
                entry.get("classification"),
                entry.get("comparison_status"),
                entry.get("comparison_reason"),
                (actual.get("target-only") or {}).get("status"),
                mapped.get("status"),
                full.get("status"),
                json.dumps(mapped.get("target_issue_identity", []), ensure_ascii=False),
            ]
        )
    for sheet in workbook.worksheets:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for column in sheet.columns:
            sheet.column_dimensions[column[0].column_letter].width = min(
                max(max(len(str(cell.value or "")) for cell in column) + 2, 12), 48
            )
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output_path)
    workbook.close()
    reopened = load_workbook(output_path, read_only=True, data_only=True)
    try:
        if set(reopened.sheetnames) != {"Summary", "Comparison"}:
            raise ValueError(
                "Human comparison workbook failed reopen sheet validation."
            )
    finally:
        reopened.close()
    return {
        "output": str(output_path),
        "rules_revision": payload.get("rules_revision"),
        "entry_count": len(payload.get("entries", [])),
        "sheets": ["Summary", "Comparison"],
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Write a human-readable comparison workbook."
    )
    parser.add_argument("--comparison", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    print(
        json.dumps(
            write_report(
                comparison_path=arguments.comparison, output_path=arguments.output
            ),
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
