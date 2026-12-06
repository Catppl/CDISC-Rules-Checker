"""Generate the global, deterministic XPT corpus for dependency selection.

This is a validation-artifact generator, not production code.  Expected context
is read directly from the reviewed Excel workbook.  The application resolver is
never used to construct expected values.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd
import pyreadstat

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx"
RULES_REVISION = (ROOT / "vendor/RULES_REVISION.txt").read_text().strip()
DEFAULT_OUTPUT = ROOT / "tests/fixtures/sdtm_cross_domain/global"
XPT_TIMESTAMP = b"01JAN26:00:00:00"
XPT_TIMESTAMP_PATTERN = re.compile(rb"\d{2}[A-Z]{3}\d{2}:\d{2}:\d{2}:\d{2}")

VERSION_SHEETS = {
    "recommendations": "单域建议",
    "evidence": "规则证据",
    "differences": "版本差异",
}
UNRELATED_POOL = ("LB", "QS", "FA", "MH", "CM", "EX", "PC", "VS", "IE", "CE")
PLACEHOLDERS = {
    "缓存未列出显式跨域文件",
    "无显式跨域文件",
    "RDOMAIN 指向的关联 domain",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _split_domains(value: Any) -> list[str]:
    result: list[str] = []
    for part in _clean(value).replace("，", ",").split(","):
        token = part.strip().upper()
        if not token or token in PLACEHOLDERS or "RDOMAIN" in token:
            continue
        if token == "SUPP--":
            # Resolve the pattern after the scenario's reviewed RDOMAIN value
            # is chosen; the resolver itself remains actual-only.
            result.append(token)
            continue
        if re.fullmatch(r"[A-Z]{2,8}", token):
            result.append(token)
    return list(dict.fromkeys(result))


def _read_rows(sheet: str, header_row: int) -> list[dict[str, Any]]:
    workbook = openpyxl.load_workbook(WORKBOOK, data_only=True, read_only=False)
    worksheet = workbook[sheet]
    headers = [
        worksheet.cell(header_row, column).value
        for column in range(2, worksheet.max_column + 1)
    ]
    rows: list[dict[str, Any]] = []
    for row_number in range(header_row + 1, worksheet.max_row + 1):
        values = [
            worksheet.cell(row_number, column).value
            for column in range(2, worksheet.max_column + 1)
        ]
        if not any(value not in (None, "") for value in values):
            continue
        item = {header: value for header, value in zip(headers, values) if header}
        item["_excel_row"] = row_number
        rows.append(item)
    return rows


def _evidence_matches(row: dict[str, Any], version: str, target_pattern: str) -> bool:
    if _clean(row.get("SDTMIG版本")) != version:
        return False
    scope = _clean(row.get("目标domain范围")).upper()
    if scope in {target_pattern.upper(), "ALL"}:
        return True
    if scope.startswith("ALL EXCEPT "):
        excluded = {
            part.strip() for part in scope.removeprefix("ALL EXCEPT ").split(",")
        }
        return target_pattern.upper() not in excluded
    if scope == "SUPP--" and target_pattern.upper().startswith("SUPP"):
        return True
    if target_pattern.upper() == "SUPP--" and scope.startswith("SUPP"):
        return True
    return scope == "AP--" and target_pattern.upper().startswith("AP")


def _core_ids(rows: list[dict[str, Any]]) -> list[str]:
    return sorted(
        {token for row in rows for token in [_clean(row.get("CORE ID"))] if token}
    )


def _actual_target(target_pattern: str) -> str:
    if target_pattern == "SUPP--":
        return "SUPPDM"
    if target_pattern == "AP--":
        return "APDM"
    return target_pattern


def _dynamic_context(target_pattern: str) -> str:
    if target_pattern == "RELREC":
        return "AE"
    return "DM"


def _choose_unrelated(target: str, context: list[str]) -> str:
    used = {target, *context}
    return next(domain for domain in UNRELATED_POOL if domain not in used)


def _fields(
    domain: str, *, dynamic_target: bool = False, rdomain: str | None = None
) -> dict[str, list[Any]]:
    fields: dict[str, list[Any]] = {
        "STUDYID": ["GLOBAL"],
        "USUBJID": ["SUBJ-01"],
        "DOMAIN": [domain],
        "SEQ": [1],
    }
    if dynamic_target:
        fields["RDOMAIN"] = [rdomain or ""]
        fields["IDVAR"] = ["SEQ"]
        fields["IDVARVAL"] = ["1"]
    return fields


def _write_xpt(
    path: Path, domain: str, *, dynamic_target: bool = False, rdomain: str | None = None
) -> dict[str, Any]:
    frame = pd.DataFrame(
        _fields(domain, dynamic_target=dynamic_target, rdomain=rdomain)
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    pyreadstat.write_xport(
        frame, str(path), table_name=domain[:8], file_format_version=5
    )
    raw = path.read_bytes()
    raw = XPT_TIMESTAMP_PATTERN.sub(XPT_TIMESTAMP, raw)
    path.write_bytes(raw)
    data, metadata = pyreadstat.read_xport(str(path), output_format="dict")
    expected_columns = list(frame.columns)
    actual_columns = list(metadata.column_names)
    checks = {
        "dataset_domain": domain,
        "columns": actual_columns,
        "row_count": len(next(iter(data.values()), [])),
        "key_values": {
            key: data[key][0] for key in ("STUDYID", "USUBJID", "DOMAIN") if key in data
        },
        "relationship_values": {
            key: data[key][0] for key in ("RDOMAIN", "IDVAR", "IDVARVAL") if key in data
        },
        "missing_values": {
            key: sum(value is None for value in data[key]) for key in data
        },
        "readback_status": "PASS",
    }
    if actual_columns != expected_columns or checks["row_count"] != 1:
        checks["readback_status"] = "FAIL"
        raise RuntimeError(f"read-back verification failed for {path}: {checks}")
    checks["sha256"] = sha256(path)
    return checks


def _build_manifest(output: Path) -> dict[str, Any]:
    recommendation_rows = _read_rows(VERSION_SHEETS["recommendations"], 5)
    evidence_rows = _read_rows(VERSION_SHEETS["evidence"], 6)
    versions = {"3.2": [], "3.3": [], "3.4": []}
    evidence_manifest: list[dict[str, Any]] = []
    matched_evidence_keys: set[tuple[str, int]] = set()
    for row in recommendation_rows:
        version = _clean(row.get("SDTMIG版本"))
        target_pattern = _clean(row.get("验证目标domain")).upper()
        if version not in versions or not target_pattern:
            continue
        target = _actual_target(target_pattern)
        static_context = _split_domains(row.get("建议一并准备的候选文件"))
        dynamic = "是" in _clean(row.get("RDOMAIN动态依赖"))
        selected_dynamic = _dynamic_context(target_pattern) if dynamic else None
        expanded_static = [
            (
                f"SUPP{selected_dynamic}"
                if token == "SUPP--" and selected_dynamic
                else token
            )
            for token in static_context
        ]
        expected_context = list(
            dict.fromkeys(
                [*expanded_static, *([selected_dynamic] if selected_dynamic else [])]
            )
        )
        expected_context = [domain for domain in expected_context if domain != target]
        unrelated = _choose_unrelated(target, expected_context)
        matching_evidence = [
            item
            for item in evidence_rows
            if _evidence_matches(item, version, target_pattern)
        ]
        scenario_id = f"G-{version}-{target_pattern}"
        scenario_dir = output / scenario_id
        files: dict[str, dict[str, Any]] = {}
        domains = [target, *expected_context, unrelated]
        for domain in dict.fromkeys(domains):
            is_dynamic_target = domain == target and dynamic
            files[domain] = _write_xpt(
                scenario_dir / f"{domain.lower()}.xpt",
                domain,
                dynamic_target=is_dynamic_target,
                rdomain=selected_dynamic if is_dynamic_target else None,
            )
        refs: list[dict[str, Any]] = []
        for item in matching_evidence:
            ref = {
                "sheet": VERSION_SHEETS["evidence"],
                "row": item["_excel_row"],
                "target_domain_scope": item.get("目标domain范围"),
                "related_domain": item.get("关联domain / 上下文"),
                "relationship_type": item.get("依赖类型"),
                "core_id": item.get("CORE ID"),
                "source_reference": item.get("规则来源引用"),
            }
            refs.append(ref)
            evidence_manifest.append({"scenario_id": scenario_id, **ref})
            matched_evidence_keys.add((version, item["_excel_row"]))
        versions[version].append(
            {
                "scenario_id": scenario_id,
                "sdtmig_version": version,
                "target_domain_pattern": target_pattern,
                "target_domain": target,
                "target_category": row.get("目标类别"),
                "relationship_type": "; ".join(
                    sorted(
                        {
                            str(item.get("依赖类型"))
                            for item in matching_evidence
                            if item.get("依赖类型")
                        }
                    )
                ),
                "related_domains_from_workbook": static_context,
                "expected_context_domains": expected_context,
                "unrelated_domains": [unrelated],
                "dynamic_rdomain": dynamic,
                "dynamic_rdomain_value": selected_dynamic,
                "study_inventory": _clean(row.get("Study domain存在性检查")) == "是",
                "recommendation_excel_row": row["_excel_row"],
                "evidence_refs": refs,
                "expected_core_ids": _core_ids(matching_evidence),
                "input_files": sorted(
                    f"{domain.lower()}.xpt" for domain in dict.fromkeys(domains)
                ),
                "readback": files,
                "status": "GENERATED",
            }
        )
    unmapped_evidence_rows = [
        {
            "sdtmig_version": _clean(row.get("SDTMIG版本")),
            "sheet": VERSION_SHEETS["evidence"],
            "row": row["_excel_row"],
            "target_domain_scope": row.get("目标domain范围"),
            "related_domain": row.get("关联domain / 上下文"),
            "relationship_type": row.get("依赖类型"),
            "core_id": row.get("CORE ID"),
            "status": "BLOCKED_UNMAPPED_EVIDENCE",
            "reason": "规则证据行的目标 pattern 没有对应的单域建议目标条目；保留为未覆盖逻辑证据，不伪造 fixture 或 expected context。",
        }
        for row in evidence_rows
        if (_clean(row.get("SDTMIG版本")), row["_excel_row"])
        not in matched_evidence_keys
    ]
    return {
        "schema_version": 1,
        "source_workbook": str(WORKBOOK.relative_to(ROOT)),
        "source_workbook_sha256": sha256(WORKBOOK),
        "rules_revision": RULES_REVISION,
        "rules_cache_sha256": sha256(ROOT / "vendor/core/resources/cache/rules.pkl"),
        "format": "XPT V5",
        "expected_source": "Excel workbook rows; resolver output is actual only",
        "versions": versions,
        "scenarios": [
            scenario for version in versions.values() for scenario in version
        ],
        "evidence_rows": evidence_manifest,
        "unmapped_evidence_rows": unmapped_evidence_rows,
        "summary": {
            "recommendation_rows": len(recommendation_rows),
            "scenario_entries": sum(len(items) for items in versions.values()),
            "evidence_rows": len(evidence_manifest),
            "unmapped_evidence_rows": len(unmapped_evidence_rows),
            "dynamic_entries": sum(
                item["dynamic_rdomain"]
                for item in (
                    scenario for version in versions.values() for scenario in version
                )
            ),
            "formats": {
                "XPT": sum(
                    len(item["input_files"])
                    for item in (
                        scenario
                        for version in versions.values()
                        for scenario in version
                    )
                )
            },
            "sas7bdat": "BLOCKED: no legal writer or reviewed fixture",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    manifest = _build_manifest(output)
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
