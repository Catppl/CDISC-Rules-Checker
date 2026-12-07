from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_rules_derived_coverage import build


class RulesDerivedCoverageTests(unittest.TestCase):
    def test_builds_traceable_status_rows_and_reopens(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "manifest.json"
            comparison = root / "comparison.json"
            output = root / "coverage.json"
            manifest.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "entries": [
                            {
                                "sdtmig_version": "3.4",
                                "target_domain": "DS",
                                "target_domain_pattern": "DS",
                                "core_id": "CORE-1",
                                "scenario_id": "F-3.4-DS",
                                "related_domains_from_rules": ["DM"],
                                "fixture_type": "generic",
                                "fixture_path": "tests/fixtures/DS",
                                "status": "READY",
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
                                "comparison_reason": "same target behavior",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = build(
                manifest_path=manifest,
                comparison_path=comparison,
                output_path=output,
            )
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result["status_counts"], {"MATCH": 1})
            self.assertEqual(payload["rows"][0]["related_domains"], ["DM"])
            self.assertEqual(
                payload["rows"][0]["fixture_declaration_status"], "READY"
            )
            self.assertEqual(
                payload["rows"][0]["post_run_validation_state"], "VALIDATED"
            )
            self.assertEqual(payload["summary"]["uncovered"], 0)


if __name__ == "__main__":
    unittest.main()
