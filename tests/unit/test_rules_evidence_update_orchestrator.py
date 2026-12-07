from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class RulesEvidenceUpdateOrchestratorTests(unittest.TestCase):
    def test_replay_builds_all_metadata_stages_without_active_writes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            active_rule_evidence = ROOT / "resources/rule-evidence"
            active_rule_evidence_existed = active_rule_evidence.exists()
            rules_json = root / "rules.json"
            recipes = root / "recipes.json"
            actual_results = root / "actual-results.json"
            rules_json.write_text(
                json.dumps(
                    {
                        "3.4": [
                            {
                                "core_id": "CORE-TEST-1",
                                "domains": {"Include": ["DS"]},
                                "datasets": [{"domain_name": "DM"}],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            recipes.write_text(
                json.dumps(
                    {
                        "recipes": [
                            {
                                "recipe_id": "generic-ds",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "DS",
                                "candidate_domains": ["DM", "LB"],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            actual_results.write_text(
                json.dumps(
                    {
                        "rules_revision": "orchestrator-test-revision",
                        "results": [],
                    }
                ),
                encoding="utf-8",
            )
            command = [
                sys.executable,
                str(ROOT / "scripts/run_rules_evidence_update.py"),
                "--cache-path",
                str(ROOT / "vendor/core/resources/cache"),
                "--rules-revision",
                "orchestrator-test-revision",
                "--previous-workbook",
                str(ROOT / "resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx"),
                "--fixture-recipes",
                str(recipes),
                "--work-root",
                str(root / "build"),
                "--rules-json",
                str(rules_json),
                "--actual-results",
                str(actual_results),
            ]
            environment = dict(os.environ)
            environment["PYTHONPATH"] = "src:scripts"
            completed = subprocess.run(
                command,
                cwd=ROOT,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(
                (
                    root / "build/orchestrator-test-revision/staging-result.json"
                ).read_text()
            )
            self.assertTrue(result["completeness"]["passed"])
            self.assertIsNotNone(result["actual_results"])
            self.assertTrue(
                (root / "build/orchestrator-test-revision/60-comparison/coverage.json").is_file()
            )
            self.assertEqual(result["promotion_gate"]["status"], "BLOCKED")
            self.assertFalse(result["promotion_gate"]["ready_for_promotion"])
            self.assertEqual(result["promotion"], "NOT_STARTED")
            self.assertEqual(
                active_rule_evidence.exists(), active_rule_evidence_existed
            )

    def test_rule_specific_augmentation_uses_augmented_workbook_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rules_json = root / "rules.json"
            recipes = root / "recipes.json"
            rule_specific = root / "rule-specific.json"
            rules_json.write_text(
                json.dumps(
                    {
                        "3.4": [
                            {
                                "core_id": "CORE-000235",
                                "domains": {"Include": ["AP--"]},
                                "datasets": [{"domain_name": "DM"}],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            recipes.write_text(
                json.dumps(
                    {
                        "recipes": [
                            {
                                "recipe_id": "generic-apdm",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "APDM",
                                "candidate_domains": ["APDM", "DM", "POOLDEF"],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            rule_specific.write_text(
                json.dumps(
                    {
                        "rules_revision": "orchestrator-rule-specific-revision",
                        "scenarios": [
                            {
                                "scenario_id": "R-3.4-APDM",
                                "sdtmig_version": "3.4",
                                "core_id": "CORE-000235",
                                "target_domain": "APDM",
                                "expected_context_domains": ["DM", "POOLDEF"],
                                "fixture_path": "tests/fixtures/sdtm_cross_domain/rules/CORE-000235/G-3.4-APDM",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            command = [
                sys.executable,
                str(ROOT / "scripts/run_rules_evidence_update.py"),
                "--cache-path",
                str(ROOT / "vendor/core/resources/cache"),
                "--rules-revision",
                "orchestrator-rule-specific-revision",
                "--previous-workbook",
                str(ROOT / "resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx"),
                "--fixture-recipes",
                str(recipes),
                "--work-root",
                str(root / "build"),
                "--rules-json",
                str(rules_json),
                "--rule-specific-manifest",
                str(rule_specific),
            ]
            environment = dict(os.environ)
            environment["PYTHONPATH"] = "src:scripts"
            completed = subprocess.run(
                command,
                cwd=ROOT,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            stage = root / "build/orchestrator-rule-specific-revision"
            result = json.loads((stage / "staging-result.json").read_text())
            dependency_path = stage / "20-excel-chain/sdtm-domain-dependencies.json"
            dependency = json.loads(dependency_path.read_text())
            augmented_path = stage / "10-workbook/SDTMIG_CrossDomain_Rule_Evidence.augmented.xlsx"
            self.assertEqual(
                dependency["source_workbook_sha256"],
                __import__("hashlib").sha256(augmented_path.read_bytes()).hexdigest(),
            )
            self.assertIn("APDM", dependency["versions"]["3.4"])
            self.assertEqual(result["rule_specific_augmentation"]["readback_status"], "PASS")


if __name__ == "__main__":
    unittest.main()
