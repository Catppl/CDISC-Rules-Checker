from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from scripts.build_evidence_completeness_report import build


class EvidenceCompletenessReportTests(unittest.TestCase):
    def test_extracts_all_exception_rows_and_status_counts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workbook_path = root / "candidate.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "自动异常"
            sheet.append(["状态", "SDTMIG版本", "CORE ID", "目标domain范围", "关联domain", "规则 hash", "原因"])
            sheet.append(["UNCOVERED", "3.4", "CORE-1", "RELREC", None, "hash-1", "missing evidence"])
            sheet.append(["BLOCKED", "3.4", "CORE-2", None, "DM", "hash-2", "missing target"])
            guidance = workbook.create_sheet("自动覆盖")
            guidance.append(["状态", "SDTMIG版本", "CORE ID", "目标domain范围", "单域建议匹配domain", "单域建议行", "处理依据"])
            guidance.append(["GUIDANCE_COVERED", "3.4", "CORE-3", "SUPP--", "SUPP--, SUPPQUAL", "42, 43", "domain guidance"])
            workbook.save(workbook_path)
            result = build(
                workbook_path=workbook_path,
                rules_revision="r1",
                output_path=root / "evidence-completeness.json",
            )
            payload = json.loads((root / "evidence-completeness.json").read_text())
            self.assertEqual(result["exception_rows"], 2)
            self.assertEqual(
                payload["summary"]["status_counts"], {"BLOCKED": 1, "UNCOVERED": 1}
            )
            self.assertEqual(
                payload["summary"]["affected_core_ids"],
                {"BLOCKED": ["CORE-2"], "UNCOVERED": ["CORE-1"]},
            )
            self.assertEqual(
                payload["summary"]["group_counts"],
                [
                    {
                        "status": "BLOCKED",
                        "reason": "missing target",
                        "target_domain_pattern": "<none>",
                        "count": 1,
                    },
                    {
                        "status": "UNCOVERED",
                        "reason": "missing evidence",
                        "target_domain_pattern": "RELREC",
                        "count": 1,
                    },
                ],
            )
            self.assertTrue(payload["summary"]["promotion_blocked"])
            self.assertEqual(len(payload["rows"]), 2)
            self.assertEqual(payload["summary"]["guidance_covered_rows"], 1)
            self.assertEqual(payload["summary"]["guidance_covered_core_ids"], ["CORE-3"])
            self.assertEqual(payload["guidance_rows"][0]["core_id"], "CORE-3")


if __name__ == "__main__":
    unittest.main()
