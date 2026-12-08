from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_domain_dependencies import applies, export

ROOT = Path(__file__).resolve().parents[2]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class DomainDependenciesBuilderTests(unittest.TestCase):
    def test_wildcard_evidence_scope_matches_concrete_ap_domain(self) -> None:
        self.assertTrue(applies("AP--", "APDM"))
        self.assertTrue(applies("ALL except AP--", "DS"))
        self.assertFalse(applies("ALL except AP--", "APDM"))

    def test_explicit_candidate_workbook_writes_traceable_staging_json(self) -> None:
        workbook = ROOT / "resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx"
        revision = (ROOT / "vendor/RULES_REVISION.txt").read_text().strip()
        source_hash = sha256(workbook)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "sdtm-domain-dependencies.json"
            result = export(
                workbook_path=workbook,
                output_path=output,
                rules_revision=revision,
                source_workbook_sha256=source_hash,
            )
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["rules_revision"], revision)
            self.assertEqual(payload["source_pipeline"], "excel-mapped-context")
            self.assertEqual(payload["source_workbook_sha256"], source_hash)
            self.assertGreater(result["domain_count"], 0)
            self.assertEqual(payload["versions"].keys(), {"3.2", "3.3", "3.4"})

    def test_wrong_hash_revision_and_active_output_fail_closed(self) -> None:
        workbook = ROOT / "resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx"
        revision = (ROOT / "vendor/RULES_REVISION.txt").read_text().strip()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "dependency.json"
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                export(
                    workbook_path=workbook,
                    output_path=output,
                    rules_revision=revision,
                    source_workbook_sha256="0" * 64,
                )
            with self.assertRaisesRegex(ValueError, "revision"):
                export(
                    workbook_path=workbook,
                    output_path=output,
                    rules_revision="wrong-revision",
                    source_workbook_sha256=sha256(workbook),
                )
            with self.assertRaisesRegex(ValueError, "active resources"):
                export(
                    workbook_path=workbook,
                    output_path=ROOT / "resources" / "dependency.json",
                    rules_revision=revision,
                    source_workbook_sha256=sha256(workbook),
                )

    def test_all_target_context_is_added_to_every_guided_domain(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workbook_path = root / "candidate.xlsx"
            workbook = __import__("openpyxl").Workbook()
            source = workbook.active
            source.title = "说明与来源"
            source["C8"] = "r1"
            evidence = workbook.create_sheet("规则证据")
            evidence.append(["序号", "SDTMIG版本", "目标", "规则", "说明", "关联", "CORE ID"])
            guidance = workbook.create_sheet("单域建议")
            guidance.append(["类别", "SDTMIG版本", "目标domain", "类别", "直接", "通用", "是否建议", "动态", "study"])
            for _ in range(4):
                guidance.append([])
            guidance.append(["标准", "3.4", "DD", "标准", "", "", "", "", ""])
            for trial_domain in ("TS", "TD", "TE", "TI"):
                guidance.append(
                    ["标准", "3.4", trial_domain, "TRIAL DESIGN", "", "", "", "", ""]
                )
            snapshot = workbook.create_sheet("规则快照")
            snapshot.append(
                [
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
                ]
            )
            snapshot.append(
                [
                    "3.4",
                    "CORE-000739",
                    "a" * 64,
                    "CROSS_DOMAIN_EVIDENCE",
                    "是",
                    "ALL",
                    "EX",
                    "EX",
                    "",
                    "",
                    0,
                    "ALL-target study context",
                ]
            )
            snapshot.append(
                [
                    "3.4",
                    "CORE-002056",
                    "b" * 64,
                    "CROSS_DOMAIN_EVIDENCE",
                    "是",
                    "ALL",
                    "",
                    "",
                    "TRIAL DESIGN",
                    "",
                    0,
                    "ALL-target trial design context",
                ]
            )
            workbook.save(workbook_path)
            workbook.close()

            output = root / "dependencies.json"
            result = export(
                workbook_path=workbook_path,
                output_path=output,
                rules_revision="r1",
                source_workbook_sha256=sha256(workbook_path),
            )
            payload = json.loads(output.read_text(encoding="utf-8"))
            dd = payload["versions"]["3.4"]["DD"]["related"]["EX"]
            self.assertEqual(dd["kind"], "study-presence")
            self.assertEqual(dd["core_ids"], ["CORE-000739"])
            for trial_domain in ("TS", "TD", "TE", "TI"):
                context = payload["versions"]["3.4"]["DD"]["related"][trial_domain]
                self.assertEqual(context["kind"], "study-presence")
                self.assertEqual(context["core_ids"], ["CORE-002056"])
                self.assertEqual(context["context_classes"], ["TRIAL DESIGN"])
            self.assertEqual(
                payload["study_presence_context"],
                {"3.4": {"EX": ["CORE-000739"]}},
            )
            self.assertEqual(
                payload["study_presence_context_classes"],
                {"3.4": {"TRIAL DESIGN": ["CORE-002056"]}},
            )
            self.assertGreater(result["domain_count"], 0)


if __name__ == "__main__":
    unittest.main()
