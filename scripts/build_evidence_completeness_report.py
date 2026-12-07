"""Extract candidate-workbook evidence exceptions into a machine-readable report."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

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
        raise ValueError(f"Evidence completeness output must be staged: {resolved}")


def build(*, workbook_path: Path, rules_revision: str, output_path: Path) -> dict[str, Any]:
    _assert_staging(output_path)
    workbook_path = workbook_path.resolve()
    output_path = output_path.resolve()
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        if "自动异常" not in workbook.sheetnames:
            raise ValueError("Candidate workbook is missing 自动异常 sheet.")
        rows = []
        for values in workbook["自动异常"].iter_rows(min_row=2, values_only=True):
            if not any(value is not None for value in values):
                continue
            rows.append(
                {
                    "status": values[0],
                    "sdtmig_version": values[1],
                    "core_id": values[2],
                    "target_domain_pattern": values[3],
                    "related_domain": values[4],
                    "rule_hash": values[5],
                    "reason": values[6],
                }
            )
        guidance_rows = []
        if "自动覆盖" in workbook.sheetnames:
            for values in workbook["自动覆盖"].iter_rows(min_row=2, values_only=True):
                if not any(value is not None for value in values):
                    continue
                guidance_rows.append(
                    {
                        "status": values[0],
                        "sdtmig_version": values[1],
                        "core_id": values[2],
                        "target_domain_pattern": values[3],
                        "guidance_domains": values[4],
                        "guidance_rows": values[5],
                        "reason": values[6],
                    }
                )
    finally:
        workbook.close()
    counts = Counter(str(row["status"]) for row in rows)
    grouped = Counter(
        (
            str(row["status"]),
            str(row["reason"] or ""),
            str(row["target_domain_pattern"] or "<none>"),
        )
        for row in rows
    )
    group_counts = [
        {
            "status": status,
            "reason": reason,
            "target_domain_pattern": target_pattern,
            "count": count,
        }
        for (status, reason, target_pattern), count in sorted(grouped.items())
    ]
    affected_core_ids = {
        status: sorted(
            {
                str(row["core_id"])
                for row in rows
                if str(row["status"]) == status and row["core_id"]
            }
        )
        for status in sorted(counts)
    }
    guidance_core_ids = sorted(
        {str(row["core_id"]) for row in guidance_rows if row["core_id"]}
    )
    payload = {
        "schema_version": 1,
        "source_pipeline": "candidate-workbook-evidence-completeness",
        "rules_revision": rules_revision,
        "source_workbook": _relative(workbook_path),
        "source_workbook_sha256": sha256_file(workbook_path),
        "rows": rows,
        "guidance_rows": guidance_rows,
        "summary": {
            "exception_rows": len(rows),
            "status_counts": dict(sorted(counts.items())),
            "group_counts": group_counts,
            "affected_core_ids": affected_core_ids,
            "guidance_covered_rows": len(guidance_rows),
            "guidance_covered_core_ids": guidance_core_ids,
            "promotion_blocked": bool(rows),
        },
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(output_path, payload)
    return {
        "output": _relative(output_path),
        "rules_revision": rules_revision,
        **payload["summary"],
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--rules-revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main() -> int:
    args = _parser().parse_args()
    print(
        json.dumps(
            build(
                workbook_path=args.workbook,
                rules_revision=args.rules_revision,
                output_path=args.output,
            ),
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
