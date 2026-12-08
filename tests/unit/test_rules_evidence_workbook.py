from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook, load_workbook

from scripts.rules_evidence_workbook import build_candidate_workbook

ROOT = Path(__file__).resolve().parents[2]


class RulesEvidenceWorkbookTests(unittest.TestCase):
    def test_candidate_adds_traceability_sheets_and_marks_uncovered(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            previous = root / "previous.xlsx"
            snapshot = root / "snapshot.json"
            classification = root / "classification.json"
            output = root / "candidate.xlsx"

            workbook = Workbook()
            workbook.active.title = "规则证据"
            evidence = workbook["规则证据"]
            evidence.cell(7, 2, "3.4")
            evidence.cell(7, 7, "CORE-1")
            workbook.create_sheet("单域建议")
            workbook.create_sheet("版本差异")
            workbook.create_sheet("说明与来源")
            workbook.save(previous)
            workbook.close()

            snapshot.write_text(
                json.dumps({"rules_revision": "r1", "rules": {}}, ensure_ascii=False),
                encoding="utf-8",
            )
            classification.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "entries": [
                            {
                                "sdtmig_version": "3.4",
                                "core_id": "CORE-1",
                                "rule_hash": "a" * 64,
                                "classification": "CROSS_DOMAIN_EVIDENCE",
                                "comparison_eligible": True,
                                "target_domain_pattern": "DS",
                                "related_domains": ["DM"],
                                "global_context_domains": ["EX"],
                                "global_context_domain_classes": [],
                                "dynamic_markers": [],
                                "reason": "static dataset dependency",
                            },
                            {
                                "sdtmig_version": "3.4",
                                "core_id": "CORE-2",
                                "rule_hash": "b" * 64,
                                "classification": "DYNAMIC",
                                "comparison_eligible": True,
                                "target_domain_pattern": "CO",
                                "related_domains": [],
                                "dynamic_markers": ["RDOMAIN"],
                                "reason": "dynamic dependency",
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            result = build_candidate_workbook(
                previous_workbook=previous,
                snapshot_path=snapshot,
                classification_path=classification,
                output_path=output,
                rules_revision="r1",
                snapshot_sha256="c" * 64,
                classification_sha256="d" * 64,
                generator="test",
                root=root,
            )

            reopened = load_workbook(output, read_only=True, data_only=True)
            try:
                self.assertIn("规则快照", reopened.sheetnames)
                self.assertIn("自动异常", reopened.sheetnames)
                self.assertIn("校验汇总", reopened.sheetnames)
                self.assertEqual(reopened["说明与来源"]["C8"].value, "r1")
                self.assertEqual(reopened["规则快照"].max_row, 3)
                snapshot_rows = list(
                    reopened["规则快照"].iter_rows(min_row=2, values_only=True)
                )
                self.assertEqual(snapshot_rows[0][7], "EX")
                self.assertIsNone(snapshot_rows[0][8])
                exception_values = [
                    row[0].value for row in reopened["自动异常"].iter_rows(min_row=2)
                ]
                self.assertEqual(exception_values, ["UNCOVERED"])
            finally:
                reopened.close()
            self.assertEqual(result["summary"]["mapped"], 1)
            self.assertEqual(result["summary"]["uncovered"], 1)

    def test_candidate_marks_dynamic_entry_covered_by_domain_guidance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            previous = root / "previous.xlsx"
            snapshot = root / "snapshot.json"
            classification = root / "classification.json"
            output = root / "candidate.xlsx"

            workbook = Workbook()
            workbook.active.title = "规则证据"
            guidance = workbook.create_sheet("单域建议")
            guidance.cell(6, 2, "3.4")
            guidance.cell(6, 3, "CO")
            guidance.cell(6, 7, "是")
            guidance.cell(6, 8, "是")
            guidance.cell(6, 9, "否")
            workbook.create_sheet("版本差异")
            workbook.create_sheet("说明与来源")
            workbook.save(previous)
            workbook.close()

            snapshot.write_text(
                json.dumps({"rules_revision": "r1", "rules": {}}, ensure_ascii=False),
                encoding="utf-8",
            )
            classification.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "entries": [
                            {
                                "sdtmig_version": "3.4",
                                "core_id": "CORE-DYNAMIC",
                                "rule_hash": "e" * 64,
                                "classification": "DYNAMIC",
                                "comparison_eligible": True,
                                "target_domain_pattern": "CO",
                                "target_domains": ["CO"],
                                "related_domains": [],
                                "dynamic_markers": ["RDOMAIN"],
                                "reason": "dynamic dependency",
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = build_candidate_workbook(
                previous_workbook=previous,
                snapshot_path=snapshot,
                classification_path=classification,
                output_path=output,
                rules_revision="r1",
                snapshot_sha256="c" * 64,
                classification_sha256="d" * 64,
                generator="test",
                root=root,
            )

            reopened = load_workbook(output, read_only=True, data_only=True)
            try:
                guidance_rows = list(
                    reopened["自动覆盖"].iter_rows(min_row=2, values_only=True)
                )
                self.assertEqual(guidance_rows[0][0], "GUIDANCE_COVERED")
                self.assertEqual(guidance_rows[0][2], "CORE-DYNAMIC")
                self.assertEqual(guidance_rows[0][4], "CO")
                self.assertEqual(reopened["自动异常"].max_row, 1)
            finally:
                reopened.close()
            self.assertEqual(result["candidate_status"], "TRACEABILITY_READY")
            self.assertEqual(result["summary"]["guidance_covered"], 1)
            self.assertEqual(result["summary"]["uncovered"], 0)

    def test_candidate_refuses_active_resource_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "resources").mkdir()
            previous = root / "previous.xlsx"
            snapshot = root / "snapshot.json"
            classification = root / "classification.json"
            workbook = Workbook()
            workbook.active.title = "规则证据"
            workbook.save(previous)
            workbook.close()
            snapshot.write_text(
                json.dumps({"rules_revision": "r1", "rules": {}}), encoding="utf-8"
            )
            classification.write_text(
                json.dumps({"rules_revision": "r1", "entries": []}), encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "active resources"):
                build_candidate_workbook(
                    previous_workbook=previous,
                    snapshot_path=snapshot,
                    classification_path=classification,
                    output_path=root / "resources" / "candidate.xlsx",
                    rules_revision="r1",
                    snapshot_sha256="a" * 64,
                    classification_sha256="b" * 64,
                    generator="test",
                    root=root,
                )


if __name__ == "__main__":
    unittest.main()
