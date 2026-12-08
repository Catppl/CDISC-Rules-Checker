"""Build a staging dependency JSON from a candidate evidence workbook.

The active ``resources/sdtm-domain-dependencies.json`` is deliberately not a
default output. Promotion is a separate, explicit operation.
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


def _assert_staging_output(path: Path) -> None:
    resolved = path.resolve()
    resources = (ROOT / "resources").resolve()
    if resolved == resources or resources in resolved.parents:
        raise ValueError(
            f"Dependency output must not write active resources: {resolved}"
        )


def applies(scope: str, value: str) -> bool:
    scope = str(scope or "").strip().upper()
    value = str(value or "").strip().upper()
    if scope == "ALL":
        return True
    if scope.startswith("ALL EXCEPT "):
        return not applies(scope.removeprefix("ALL EXCEPT "), value)
    for token in (part.strip() for part in scope.split(",")):
        if token == value:
            return True
        if token.endswith("--") and value.startswith(token[:-2]):
            return True
    return False


def export(
    *,
    workbook_path: Path,
    output_path: Path,
    rules_revision: str,
    source_workbook_sha256: str,
) -> dict[str, object]:
    """Export a candidate workbook to a traceable staging dependency JSON."""

    _assert_staging_output(output_path)
    workbook_path = workbook_path.resolve()
    output_path = output_path.resolve()
    if not workbook_path.is_file():
        raise ValueError(f"Candidate workbook was not found: {workbook_path}")
    actual_sha256 = _sha256(workbook_path)
    if actual_sha256 != source_workbook_sha256:
        raise ValueError(
            "Candidate workbook SHA-256 does not match the supplied source hash."
        )

    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        required_sheets = {"说明与来源", "规则证据", "单域建议"}
        missing = sorted(required_sheets - set(workbook.sheetnames))
        if missing:
            raise ValueError(f"Candidate workbook is missing sheets: {missing}")
        workbook_revision = workbook["说明与来源"]["C8"].value
        if workbook_revision != rules_revision:
            raise ValueError(
                "Candidate workbook and requested rules revision do not match."
            )
        evidence = [
            row[1:7]
            for row in workbook["规则证据"].iter_rows(min_row=7, values_only=True)
            if len(row) > 1 and row[1]
        ]
        versions: dict[str, dict[str, object]] = {}
        study_presence_context: dict[str, dict[str, set[str]]] = {}
        study_presence_context_classes: dict[str, dict[str, set[str]]] = {}
        if "规则快照" in workbook.sheetnames:
            for row in workbook["规则快照"].iter_rows(min_row=2, values_only=True):
                if len(row) < 2 or not row[0] or not row[1]:
                    continue
                version = str(row[0]).strip()
                core_id = str(row[1]).strip()
                if len(row) > 7 and row[7]:
                    for domain in str(row[7]).split(","):
                        domain = domain.strip().upper()
                        if domain:
                            study_presence_context.setdefault(version, {}).setdefault(
                                domain, set()
                            ).add(core_id)
                if len(row) > 8 and row[8]:
                    for context_class in str(row[8]).split(","):
                        context_class = context_class.strip().upper()
                        if context_class:
                            study_presence_context_classes.setdefault(
                                version, {}
                            ).setdefault(context_class, set()).add(core_id)
        guidance_covered: list[dict[str, object]] = []
        domains_by_category: dict[str, dict[str, set[str]]] = {}
        for row in workbook["单域建议"].iter_rows(min_row=6, values_only=True):
            _, version, domain, category, *_ = row
            if not version or not domain:
                continue
            category_name = str(category or "").strip().upper()
            if category_name:
                domains_by_category.setdefault(str(version), {}).setdefault(
                    category_name, set()
                ).add(str(domain).strip().upper())
        if "自动覆盖" in workbook.sheetnames:
            for row in workbook["自动覆盖"].iter_rows(min_row=2, values_only=True):
                if not any(value is not None for value in row):
                    continue
                guidance_covered.append(
                    {
                        "status": row[0],
                        "sdtmig_version": row[1],
                        "core_id": row[2],
                        "target_domain_pattern": row[3],
                        "guidance_domains": row[4],
                        "guidance_rows": row[5],
                        "reason": row[6],
                    }
                )
        for row in workbook["单域建议"].iter_rows(min_row=6, values_only=True):
            _, version, domain, category, direct, generic, _, dynamic, study, *_ = row
            if not version or not domain:
                continue
            category_name = str(category or "").strip().upper()
            if category_name:
                domains_by_category.setdefault(str(version), {}).setdefault(
                    category_name, set()
                ).add(str(domain).strip().upper())
            candidates = {
                domain_name: kind
                for relationships, kind in ((generic, "general"), (direct, "direct"))
                for domain_name in str(relationships or "").split(", ")
                if domain_name and domain_name.isascii() and domain_name.isupper()
            }
            related: dict[str, dict[str, object]] = {}
            for candidate, kind in sorted(candidates.items()):
                ids = sorted(
                    {
                        core_id
                        for v, scope, classes, ref, _, core_id in evidence
                        if v == version
                        and ref == candidate
                        and applies(scope, "SUPP--" if domain == "SUPPQUAL" else domain)
                        and applies(classes, category)
                    }
                )
                related[candidate] = {"kind": kind, "core_ids": ids}
            for candidate, core_ids in sorted(
                study_presence_context.get(str(version), {}).items()
            ):
                existing = related.get(candidate)
                if existing is None:
                    related[candidate] = {
                        "kind": "study-presence",
                        "core_ids": sorted(core_ids),
                    }
                else:
                    existing_kinds = {
                        value.strip()
                        for value in str(existing.get("kind", "")).split("+")
                        if value.strip()
                    }
                    existing_kinds.add("study-presence")
                    existing["kind"] = "+".join(sorted(existing_kinds))
                    existing["core_ids"] = sorted(
                        set(existing.get("core_ids", [])) | core_ids
                    )
            for context_class, core_ids in sorted(
                study_presence_context_classes.get(str(version), {}).items()
            ):
                for candidate in sorted(
                    domains_by_category.get(str(version), {}).get(context_class, set())
                ):
                    existing = related.get(candidate)
                    if existing is None:
                        related[candidate] = {
                            "kind": "study-presence",
                            "core_ids": sorted(core_ids),
                            "context_classes": [context_class],
                        }
                    else:
                        existing_kinds = {
                            value.strip()
                            for value in str(existing.get("kind", "")).split("+")
                            if value.strip()
                        }
                        existing_kinds.add("study-presence")
                        existing["kind"] = "+".join(sorted(existing_kinds))
                        existing["core_ids"] = sorted(
                            set(existing.get("core_ids", [])) | core_ids
                        )
                        existing["context_classes"] = sorted(
                            set(existing.get("context_classes", [])) | {context_class}
                        )
            versions.setdefault(str(version), {})[str(domain)] = {
                "related": related,
                "dynamic": str(dynamic or "").startswith("是"),
                "study_inventory": str(study or "") == "是",
            }
    finally:
        workbook.close()

    payload = {
        "schema_version": 1,
        "rules_revision": rules_revision,
        "source_pipeline": "excel-mapped-context",
        "source_workbook": _relative(workbook_path),
        "source_workbook_sha256": actual_sha256,
        "generated_by": "scripts/build_domain_dependencies.py",
        "guidance_covered": guidance_covered,
        "study_presence_context": {
            version: {
                domain: sorted(core_ids)
                for domain, core_ids in sorted(domains.items())
            }
            for version, domains in sorted(study_presence_context.items())
        },
        "study_presence_context_classes": {
            version: {
                context_class: sorted(core_ids)
                for context_class, core_ids in sorted(classes.items())
            }
            for version, classes in sorted(study_presence_context_classes.items())
        },
        "versions": versions,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    return {
        "output": _relative(output_path),
        "rules_revision": rules_revision,
        "source_workbook": _relative(workbook_path),
        "source_workbook_sha256": actual_sha256,
        "version_count": len(versions),
        "domain_count": sum(len(domains) for domains in versions.values()),
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build a staging SDTM domain dependency JSON from a candidate workbook."
    )
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rules-revision", required=True)
    parser.add_argument("--source-workbook-sha256", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    result = export(
        workbook_path=arguments.workbook,
        output_path=arguments.output,
        rules_revision=arguments.rules_revision,
        source_workbook_sha256=arguments.source_workbook_sha256,
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
