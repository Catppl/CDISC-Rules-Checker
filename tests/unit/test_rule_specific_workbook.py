from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

from scripts.augment_rule_specific_workbook import augment

ROOT = Path(__file__).resolve().parents[2]


class RuleSpecificWorkbookTests(unittest.TestCase):
    def test_augmentation_is_staging_only_and_reopenable(self) -> None:
        source = ROOT / "resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "fixture-manifest.json"
            manifest.write_text(
                json.dumps(
                    {
                        "scenarios": [
                            {
                                "scenario_id": "R-3.2-APDM",
                                "sdtmig_version": "3.2",
                                "target_domain": "APDM",
                                "expected_context_domains": ["DM", "POOLDEF"],
                            },
                            {
                                "scenario_id": "R-3.3-APDM",
                                "sdtmig_version": "3.3",
                                "target_domain": "APDM",
                                "expected_context_domains": ["DM", "POOLDEF"],
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )
            output = root / "candidate.xlsx"
            result = augment(
                workbook_path=source,
                fixture_manifest_path=manifest,
                output_path=output,
            )
            self.assertEqual(result["readback_status"], "PASS")
            workbook = load_workbook(output, read_only=True, data_only=True)
            try:
                pairs = {
                    (str(row[1] or ""), str(row[2] or ""))
                    for row in workbook["单域建议"].iter_rows(min_row=6, values_only=True)
                }
            finally:
                workbook.close()
            self.assertIn(("3.2", "APDM"), pairs)
            self.assertIn(("3.3", "APDM"), pairs)
            self.assertFalse(output.resolve().is_relative_to((ROOT / "resources").resolve()))


if __name__ == "__main__":
    unittest.main()
