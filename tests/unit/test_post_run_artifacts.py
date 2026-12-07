from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

from scripts.build_rules_derived_core_index import build_post_run_index
from scripts.write_sdtm_cross_domain_comparison_xlsx import write_report


class PostRunArtifactsTests(unittest.TestCase):
    def test_post_run_index_and_human_workbook_reopen(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "manifest.json"
            actual = root / "actual.json"
            comparison = root / "comparison.json"
            manifest.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "entries": [
                            {
                                "sdtmig_version": "3.4",
                                "target_domain": "DS",
                                "scenario_id": "F-3.4-DS",
                                "core_id": "CORE-1",
                                "related_domains_from_rules": ["DM"],
                                "fixture_type": "generic",
                                "fixture_path": "fixtures/generic",
                                "status": "PENDING_REOPEN",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            actual.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "results": [
                            {
                                "scenario_id": "F-3.4-DS",
                                "scopes": [
                                    {
                                        "scope": "mapped-context",
                                        "core_outcomes": {
                                            "CORE-1": {"status": "SUCCESS"}
                                        },
                                    },
                                    {
                                        "scope": "full-study",
                                        "core_outcomes": {
                                            "CORE-1": {"status": "SUCCESS"}
                                        },
                                    },
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            comparison.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "entries": [
                            {
                                "sdtmig_version": "3.4",
                                "target_domain": "DS",
                                "core_id": "CORE-1",
                                "comparison_status": "MATCH",
                                "comparison_reason": "same",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            index_result = build_post_run_index(
                manifest_path=manifest,
                actual_results_path=actual,
                comparison_path=comparison,
                output_path=root / "core-index.json",
            )
            self.assertEqual(index_result["unique_core_ids"], 1)
            index = json.loads((root / "core-index.json").read_text())
            self.assertEqual(index["source_pipeline"], "rules-derived-full-study")
            self.assertEqual(
                index["core_ids"]["CORE-1"]["entries"][0]["validation"]["comparison"][
                    "status"
                ],
                "MATCH",
            )
            self.assertEqual(
                index["core_ids"]["CORE-1"]["entries"][0][
                    "fixture_declaration_status"
                ],
                "PENDING_REOPEN",
            )
            self.assertEqual(
                index["core_ids"]["CORE-1"]["entries"][0][
                    "post_run_validation_state"
                ],
                "VALIDATED",
            )
            report = root / "comparison.xlsx"
            result = write_report(comparison_path=comparison, output_path=report)
            self.assertEqual(result["sheets"], ["Summary", "Comparison"])
            reopened = load_workbook(report, read_only=True, data_only=True)
            try:
                self.assertEqual(reopened.sheetnames, ["Summary", "Comparison"])
                self.assertEqual(reopened["Comparison"].max_row, 2)
            finally:
                reopened.close()


if __name__ == "__main__":
    unittest.main()
