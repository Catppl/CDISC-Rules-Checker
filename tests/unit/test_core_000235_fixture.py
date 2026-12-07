from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.generate_core_000235_fixture import generate


class Core000235FixtureTests(unittest.TestCase):
    def test_rule_specific_fixture_is_reopenable_and_traceable(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = generate(Path(directory))
            self.assertEqual(result["scenario_count"], 3)
            self.assertEqual(result["readback_failures"], 0)
            manifest = json.loads((Path(directory) / "manifest.json").read_text())
            self.assertEqual(manifest["core_id"], "CORE-000235")
            self.assertEqual(
                {scenario["sdtmig_version"] for scenario in manifest["scenarios"]},
                {"3.2", "3.3", "3.4"},
            )
            for scenario in manifest["scenarios"]:
                self.assertEqual(
                    scenario["readback"]["APDM"]["key_values"]["RSUBJID"],
                    "P001",
                )
                self.assertEqual(
                    scenario["readback"]["APDM"]["readback_status"], "PASS"
                )


if __name__ == "__main__":
    unittest.main()
