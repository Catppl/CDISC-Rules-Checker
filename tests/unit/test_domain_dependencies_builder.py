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


if __name__ == "__main__":
    unittest.main()
