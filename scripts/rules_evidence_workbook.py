"""Candidate workbook staging helpers.

The existing workbook remains the evidence baseline.  This module only adds
machine-generated traceability sheets; it does not infer new cross-domain
business relationships or modify the active workbook.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

SNAPSHOT_HEADERS = (
    "SDTMIG版本",
    "CORE ID",
    "规则 hash",
    "分类",
    "比较资格",
    "目标domain范围",
    "关联domain",
    "全局上下文domain",
    "全局上下文类别",
    "动态标记",
    "已有evidence行数",
    "说明",
)
EXCEPTION_HEADERS = (
    "状态",
    "SDTMIG版本",
    "CORE ID",
    "目标domain范围",
    "关联domain",
    "规则 hash",
    "原因",
)
SUMMARY_HEADERS = ("指标", "数值", "状态/说明")
GUIDANCE_HEADERS = (
    "状态",
    "SDTMIG版本",
    "CORE ID",
    "目标domain范围",
    "单域建议匹配domain",
    "单域建议行",
    "处理依据",
)


def _text(value: object) -> str:
    return "" if value is None else str(value).strip()


def _relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def parse_existing_evidence(workbook_path: Path) -> Counter[tuple[str, str]]:
    """Return evidence row counts keyed by SDTMIG version and CORE ID."""

    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        if "规则证据" not in workbook.sheetnames:
            raise ValueError("Workbook is missing the 规则证据 sheet.")
        counts: Counter[tuple[str, str]] = Counter()
        sheet = workbook["规则证据"]
        for row in sheet.iter_rows(min_row=7, values_only=True):
            version = _text(row[1] if len(row) > 1 else "")
            core_id = _text(row[6] if len(row) > 6 else "")
            if version and core_id:
                counts[(version, core_id)] += 1
        return counts
    finally:
        workbook.close()


def parse_domain_guidance(workbook_path: Path) -> dict[tuple[str, str], dict[str, object]]:
    """Read target-domain guidance rows used by the resolver."""

    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        if "单域建议" not in workbook.sheetnames:
            raise ValueError("Workbook is missing the 单域建议 sheet.")
        guidance: dict[tuple[str, str], dict[str, object]] = {}
        for row_number, row in enumerate(
            workbook["单域建议"].iter_rows(min_row=6, values_only=True), start=6
        ):
            version = _text(row[1] if len(row) > 1 else "")
            domain = _text(row[2] if len(row) > 2 else "").upper()
            if not version or not domain:
                continue
            guidance[(version, domain)] = {
                "row": row_number,
                "candidate": _text(row[6] if len(row) > 6 else ""),
                "dynamic": _text(row[7] if len(row) > 7 else ""),
                "study_inventory": _text(row[8] if len(row) > 8 else ""),
            }
        return guidance
    finally:
        workbook.close()


def _matches_pattern(domain: str, pattern: str) -> bool:
    pattern = pattern.upper().strip()
    return pattern == "ALL" or domain == pattern or (
        pattern.endswith("--") and domain.startswith(pattern[:-2])
    )


def _guidance_for_entry(
    entry: dict[str, object],
    guidance: dict[tuple[str, str], dict[str, object]],
) -> list[tuple[str, dict[str, object]]]:
    """Return all guidance rows covering an entry's target pattern."""

    version = _text(entry.get("sdtmig_version"))
    patterns = [
        _text(value).upper()
        for value in (entry.get("target_domains") or [])
        if _text(value)
    ]
    exclusions = [
        _text(value).upper()
        for value in (entry.get("domain_exclusions") or [])
        if _text(value)
    ]
    rows = [
        (domain, record)
        for (row_version, domain), record in guidance.items()
        if row_version == version
        and (
            (patterns and any(_matches_pattern(domain, pattern) for pattern in patterns))
            or (
                not patterns
                and exclusions
                and not any(_matches_pattern(domain, pattern) for pattern in exclusions)
            )
        )
    ]
    return sorted(rows, key=lambda item: (item[0], int(item[1]["row"])))


def _replace_sheet(workbook: Any, title: str) -> Any:
    if title in workbook.sheetnames:
        del workbook[title]
    return workbook.create_sheet(title)


def _write_table(
    sheet: Any, headers: tuple[str, ...], rows: list[tuple[object, ...]]
) -> None:
    sheet.append(list(headers))
    for row in rows:
        sheet.append(list(row))
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    for column in sheet.columns:
        values = [len(_text(cell.value)) for cell in column]
        if values:
            sheet.column_dimensions[column[0].column_letter].width = min(
                max(max(values) + 2, 12), 48
            )


def build_candidate_workbook(
    *,
    previous_workbook: Path,
    snapshot_path: Path,
    classification_path: Path,
    output_path: Path,
    rules_revision: str,
    snapshot_sha256: str,
    classification_sha256: str,
    generator: str,
    root: Path,
) -> dict[str, Any]:
    """Create a candidate workbook and independently reopen it for checks."""

    resolved_output = output_path.resolve()
    resources_root = (root / "resources").resolve()
    if resolved_output == resources_root or resources_root in resolved_output.parents:
        raise ValueError(
            f"Candidate output must not write active resources: {resolved_output}"
        )
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    classification = json.loads(classification_path.read_text(encoding="utf-8"))
    if snapshot.get("rules_revision") != rules_revision:
        raise ValueError("Rules snapshot revision does not match workbook revision.")
    if classification.get("rules_revision") != rules_revision:
        raise ValueError(
            "Rules classification revision does not match workbook revision."
        )

    evidence_counts = parse_existing_evidence(previous_workbook)
    domain_guidance = parse_domain_guidance(previous_workbook)
    workbook = load_workbook(previous_workbook)
    try:
        source_sheet = (
            workbook["说明与来源"] if "说明与来源" in workbook.sheetnames else None
        )
        if source_sheet is not None:
            # C8 is the workbook's machine-readable revision authority.  A
            # candidate generated for a new rules revision must not retain the
            # previous workbook's revision label.
            source_sheet["C8"] = rules_revision
            # Preserve existing content and append a machine-generated provenance block.
            start_row = max(source_sheet.max_row + 2, 2)
            source_sheet.cell(start_row, 2, "自动生成追溯")
            provenance = [
                ("rules revision", rules_revision, "vendor/RULES_REVISION.txt"),
                (
                    "rules snapshot SHA-256",
                    snapshot_sha256,
                    _relative(snapshot_path, root),
                ),
                (
                    "rules classification SHA-256",
                    classification_sha256,
                    _relative(classification_path, root),
                ),
                (
                    "source pipeline",
                    "rules-snapshot + existing-workbook-evidence",
                    generator,
                ),
                (
                    "candidate status",
                    "TRACEABILITY_CANDIDATE",
                    "Evidence parser; no active promotion",
                ),
            ]
            for offset, (label, value, source) in enumerate(provenance, start=1):
                source_sheet.cell(start_row + offset, 2, label)
                source_sheet.cell(start_row + offset, 3, value)
                source_sheet.cell(start_row + offset, 4, source)

        snapshot_sheet = _replace_sheet(workbook, "规则快照")
        snapshot_rows: list[tuple[object, ...]] = []
        for entry in classification.get("entries", []):
            key = (_text(entry.get("sdtmig_version")), _text(entry.get("core_id")))
            snapshot_rows.append(
                (
                    key[0],
                    key[1],
                    entry.get("rule_hash", ""),
                    entry.get("classification", ""),
                    "是" if entry.get("comparison_eligible") else "否",
                    entry.get("target_domain_pattern", ""),
                    ", ".join(entry.get("related_domains", [])),
                    ", ".join(entry.get("global_context_domains", [])),
                    ", ".join(entry.get("global_context_domain_classes", [])),
                    ", ".join(entry.get("dynamic_markers", [])),
                    evidence_counts.get(key, 0),
                    entry.get("reason", ""),
                )
            )
        _write_table(snapshot_sheet, SNAPSHOT_HEADERS, snapshot_rows)

        exception_sheet = _replace_sheet(workbook, "自动异常")
        exception_rows: list[tuple[object, ...]] = []
        guidance_sheet = _replace_sheet(workbook, "自动覆盖")
        guidance_rows: list[tuple[object, ...]] = []
        guidance_covered = 0
        for entry in classification.get("entries", []):
            key = (_text(entry.get("sdtmig_version")), _text(entry.get("core_id")))
            classification_name = _text(entry.get("classification"))
            evidence_count = evidence_counts.get(key, 0)
            matched_guidance = _guidance_for_entry(entry, domain_guidance)
            guidance_eligible = (
                classification_name == "DYNAMIC"
                and evidence_count == 0
                and bool(matched_guidance)
            )
            if guidance_eligible:
                guidance_covered += 1
                guidance_rows.append(
                    (
                        "GUIDANCE_COVERED",
                        key[0],
                        key[1],
                        entry.get("target_domain_pattern", ""),
                        ", ".join(domain for domain, _ in matched_guidance),
                        ", ".join(str(record["row"]) for _, record in matched_guidance),
                        "单域建议提供目标域级 guidance；mapped/full comparison 仍由独立 rules snapshot 驱动",
                    )
                )
                continue
            if classification_name in {"BLOCKED", "UNRESOLVED"}:
                status = classification_name
            elif entry.get("comparison_eligible") and evidence_count == 0:
                status = "UNCOVERED"
            else:
                continue
            exception_rows.append(
                (
                    status,
                    key[0],
                    key[1],
                    entry.get("target_domain_pattern", ""),
                    ", ".join(entry.get("related_domains", [])),
                    entry.get("rule_hash", ""),
                    entry.get("reason", ""),
                )
            )
        _write_table(exception_sheet, EXCEPTION_HEADERS, exception_rows)
        _write_table(guidance_sheet, GUIDANCE_HEADERS, guidance_rows)

        total = len(classification.get("entries", []))
        eligible = sum(
            bool(entry.get("comparison_eligible"))
            for entry in classification.get("entries", [])
        )
        mapped = sum(
            bool(entry.get("comparison_eligible"))
            and evidence_counts.get(
                (_text(entry.get("sdtmig_version")), _text(entry.get("core_id"))), 0
            )
            > 0
            for entry in classification.get("entries", [])
        )
        uncovered = eligible - mapped - guidance_covered
        blocked = sum(
            entry.get("classification") == "BLOCKED"
            for entry in classification.get("entries", [])
        )
        unresolved = sum(
            entry.get("classification") == "UNRESOLVED"
            for entry in classification.get("entries", [])
        )
        summary_sheet = _replace_sheet(workbook, "校验汇总")
        summary_rows = [
            ("rules_revision", rules_revision, "candidate input"),
            ("rules snapshot entries", total, "classification source"),
            (
                "comparison-eligible entries",
                eligible,
                "CROSS_DOMAIN_EVIDENCE + DYNAMIC",
            ),
            ("eligible entries with existing evidence", mapped, "parsed from 规则证据"),
            (
                "eligible entries covered by domain guidance",
                guidance_covered,
                "parsed from 单域建议; no CORE row invented",
            ),
            ("eligible entries without evidence", uncovered, "UNCOVERED; not PASS"),
            ("BLOCKED entries", blocked, "requires explicit handling"),
            ("UNRESOLVED entries", unresolved, "requires explicit handling"),
            (
                "existing evidence rows",
                sum(evidence_counts.values()),
                "baseline workbook",
            ),
            (
                "candidate status",
                "BLOCKED"
                if uncovered or blocked or unresolved
                else "TRACEABILITY_READY",
                "No active promotion performed",
            ),
        ]
        _write_table(summary_sheet, SUMMARY_HEADERS, summary_rows)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(output_path)
    finally:
        workbook.close()

    reopen = load_workbook(output_path, read_only=True, data_only=True)
    try:
        required_sheets = {
            "单域建议",
            "版本差异",
            "规则证据",
            "说明与来源",
            "规则快照",
            "自动异常",
            "校验汇总",
            "自动覆盖",
        }
        missing = sorted(required_sheets - set(reopen.sheetnames))
        if missing:
            raise ValueError(f"Candidate workbook is missing sheets: {missing}")
        row_counts = {
            title: reopen[title].max_row or 0
            for title in ("规则快照", "自动异常", "校验汇总")
        }
    finally:
        reopen.close()
    return {
        "rules_revision": rules_revision,
        "source_pipeline": "rules-snapshot + existing-workbook-evidence",
        "snapshot_sha256": snapshot_sha256,
        "classification_sha256": classification_sha256,
        "candidate_workbook": _relative(output_path, root),
        "candidate_status": "BLOCKED"
        if uncovered or blocked or unresolved
        else "TRACEABILITY_READY",
        "row_counts": row_counts,
        "summary": {
            "classification_entries": total,
            "comparison_eligible": eligible,
            "mapped": mapped,
            "guidance_covered": guidance_covered,
            "uncovered": uncovered,
            "blocked": blocked,
            "unresolved": unresolved,
        },
    }
