from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_promotion_manifest import build


class PromotionManifestTests(unittest.TestCase):
    def test_builds_complete_blocked_release_contract_without_self_hash(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stage = root / "stage"
            paths = [
                "10-workbook/SDTMIG_CrossDomain_Rule_Evidence.candidate.xlsx",
                "10-workbook/evidence-completeness.json",
                "20-excel-chain/sdtm-domain-dependencies.json",
                "00-inputs/core-rule-catalog.json",
                "00-inputs/rules-snapshot.json",
                "00-inputs/rules-classification.json",
                "00-inputs/expected-domain-inventory.json",
                "30-full-study-chain/full-study-manifest.json",
                "60-comparison/comparison-set.json",
                "60-comparison/normalized-comparison.json",
                "60-comparison/core-index.json",
                "60-comparison/coverage.json",
                "60-comparison/cross-domain-comparison.xlsx",
            ]
            for relative in paths:
                path = stage / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(relative, encoding="utf-8")
            output = stage / "90-promotion/promotion-manifest.json"
            result = build(
                rules_revision="r1",
                stage_root=stage,
                output_path=output,
                promotion_gate={
                    "status": "BLOCKED",
                    "blockers": ["uncovered evidence"],
                },
            )
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertFalse(result["promotion_allowed"])
            self.assertFalse(payload["promotion_allowed"])
            self.assertNotIn(
                "promotion-manifest",
                {artifact["role"] for artifact in payload["artifacts"]},
            )
            self.assertEqual(payload["rules_revision"], "r1")
            self.assertEqual(len(payload["artifacts"]), 16)


if __name__ == "__main__":
    unittest.main()
