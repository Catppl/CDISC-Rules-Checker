"""Export the reviewed SDTMIG workbook as a versioned application resource."""

import json
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]


def applies(scope: str, value: str) -> bool:
    if scope == "ALL":
        return True
    if scope.startswith("ALL except "):
        return not applies(scope.removeprefix("ALL except "), value)
    return value in scope.split(", ")


def export() -> None:
    workbook = load_workbook(
        ROOT / "resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx",
        read_only=True,
        data_only=True,
    )
    try:
        revision = workbook["说明与来源"]["C8"].value
        if revision != (ROOT / "vendor/RULES_REVISION.txt").read_text().strip():
            raise ValueError("Workbook and bundled CORE rules revisions do not match.")
        evidence = [
            row[1:7]
            for row in workbook["规则证据"].iter_rows(min_row=7, values_only=True)
            if row[1]
        ]
        versions = {}
        for row in workbook["单域建议"].iter_rows(min_row=6, values_only=True):
            _, version, domain, category, direct, generic, _, dynamic, study, *_ = row
            if not version:
                continue
            candidates = {
                domain_name: kind
                for relationships, kind in ((generic, "general"), (direct, "direct"))
                for domain_name in (relationships or "").split(", ")
                if domain_name and domain_name.isascii() and domain_name.isupper()
            }
            related = {}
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
            versions.setdefault(version, {})[domain] = {
                "related": related,
                "dynamic": dynamic.startswith("是"),
                "study_inventory": study == "是",
            }
    finally:
        workbook.close()

    (ROOT / "resources/sdtm-domain-dependencies.json").write_text(
        json.dumps(
            {"rules_revision": revision, "versions": versions}, separators=(",", ":")
        )
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    export()
