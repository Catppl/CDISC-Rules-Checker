from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from cdisc_rules_checker.rules_snapshot import (
    build_classification,
    build_snapshot,
    write_json,
)
from scripts.generate_rules_derived_full_study import build_full_study_artifacts


def rule(core_id: str, **fields: object) -> dict[str, object]:
    return {
        "core_id": core_id,
        "domains": {"Include": [fields.pop("target", "DS")]},
        **fields,
    }


class RulesDerivedFullStudyTests(unittest.TestCase):
    def test_builder_uses_rules_and_recipe_not_excel(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            recipe_path = root / "recipes.json"
            output = root / "build"
            snapshot = build_snapshot(
                {
                    "3.4": [
                        rule(
                            "CORE-1",
                            datasets=[{"domain_name": "DM"}],
                        ),
                        rule("CORE-2", target="CO", conditions={"value": "RDOMAIN"}),
                    ]
                },
                rules_revision="r1",
                source={"cache_sha256": "c" * 64},
            )
            classification = build_classification(snapshot)
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            recipe_path.write_text(
                json.dumps(
                    {
                        "recipes": [
                            {
                                "recipe_id": "generic-3.4",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "*",
                                "candidate_domains": ["DM", "LB", "TA", "TV"],
                                "fixture_type": "generic",
                                "fixture_path": "fixtures/generic",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            result = build_full_study_artifacts(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                fixture_recipes=recipe_path,
                output_dir=output,
            )
            universe = json.loads(
                (output / "rules-derived-full-study-universe.json").read_text()
            )
            manifest = json.loads((output / "full-study-manifest.json").read_text())
            self.assertEqual(result["entry_count"], 2)
            self.assertEqual(universe["source_pipeline"], "rules-derived-full-study")
            by_id = {entry["core_id"]: entry for entry in universe["entries"]}
            self.assertIn("DM", by_id["CORE-1"]["candidate_domains"])
            self.assertIn("LB", by_id["CORE-1"]["candidate_domains"])
            self.assertEqual(by_id["CORE-2"]["status"], "DECLARED")
            self.assertEqual(manifest["source_universe_sha256"], result_sha(output))

    def test_missing_recipe_is_explicitly_blocked_and_active_output_rejected(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = build_snapshot(
                {"3.4": [rule("CORE-1", datasets=[{"domain_name": "DM"}])]},
                rules_revision="r1",
                source={},
            )
            classification = build_classification(snapshot)
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            recipes = root / "recipes.json"
            recipes.write_text(
                json.dumps(
                    {
                        "recipes": [
                            {
                                "recipe_id": "ae-only",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "AE",
                                "candidate_domains": ["AE", "DM"],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            result = build_full_study_artifacts(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                fixture_recipes=recipes,
                output_dir=root / "out",
            )
            self.assertEqual(result["status_counts"], {"BLOCKED": 1})
            with self.assertRaisesRegex(ValueError, "active resources"):
                build_full_study_artifacts(
                    snapshot_path=snapshot_path,
                    classification_path=classification_path,
                    fixture_recipes=recipes,
                    output_dir=Path(__file__).resolve().parents[2]
                    / "resources"
                    / "_test-do-not-write",
                )

    def test_excluded_domain_rule_uses_independent_recipe_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = build_snapshot(
                {
                    "3.4": [
                        {
                            "core_id": "CORE-EXCLUDE",
                            "domains": {"Exclude": ["SUPP--"]},
                            "conditions": {"field": "SUPP--"},
                        }
                    ]
                },
                rules_revision="r1",
                source={},
            )
            classification = build_classification(snapshot)
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            recipes = root / "recipes.json"
            expected_inventory = root / "expected-inventory.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            recipes.write_text(
                json.dumps(
                    {
                        "recipes": [
                            {
                                "recipe_id": "generic-ae",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "AE",
                                "candidate_domains": ["AE"],
                                "fixture_path": "fixtures/ae",
                            },
                            {
                                "recipe_id": "generic-ds",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "DS",
                                "candidate_domains": ["DS"],
                                "fixture_path": "fixtures/ds",
                            },
                            {
                                "recipe_id": "generic-suppdm",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "SUPPDM",
                                "candidate_domains": ["SUPPDM"],
                                "fixture_path": "fixtures/suppdm",
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )
            expected_inventory.write_text(
                json.dumps(
                    {
                        "inventory_role": "expected-domain-universe",
                        "domain_inventory": {"3.4": ["AE", "DS", "SUPPDM"]},
                    }
                ),
                encoding="utf-8",
            )
            result = build_full_study_artifacts(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                fixture_recipes=recipes,
                output_dir=root / "out",
                expected_domain_inventory_path=expected_inventory,
            )
            universe = json.loads(
                (root / "out/rules-derived-full-study-universe.json").read_text()
            )
            self.assertEqual(result["entry_count"], 2)
            self.assertEqual(
                [entry["target_domain"] for entry in universe["entries"]], ["AE", "DS"]
            )

    def test_static_excluded_domain_rule_uses_independent_recipe_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = build_snapshot(
                {
                    "3.4": [
                        {
                            "core_id": "CORE-STATIC-EXCLUDE",
                            "domains": {"Exclude": ["DM"]},
                            "datasets": [{"domain_name": "DM"}],
                        }
                    ]
                },
                rules_revision="r1",
                source={},
            )
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            recipes = root / "recipes.json"
            expected_inventory = root / "expected-inventory.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, build_classification(snapshot))
            recipes.write_text(
                json.dumps(
                    {
                        "recipes": [
                            {
                                "recipe_id": "generic-ae",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "AE",
                                "candidate_domains": ["AE", "DM"],
                                "fixture_path": "fixtures/ae",
                            },
                            {
                                "recipe_id": "generic-dm",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "DM",
                                "candidate_domains": ["DM"],
                                "fixture_path": "fixtures/dm",
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )
            expected_inventory.write_text(
                json.dumps(
                    {
                        "inventory_role": "expected-domain-universe",
                        "domain_inventory": {"3.4": ["AE", "DM"]},
                    }
                ),
                encoding="utf-8",
            )
            result = build_full_study_artifacts(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                fixture_recipes=recipes,
                output_dir=root / "out",
                expected_domain_inventory_path=expected_inventory,
            )
            universe = json.loads(
                (root / "out/rules-derived-full-study-universe.json").read_text()
            )
            self.assertEqual(result["entry_count"], 1)
            self.assertEqual(universe["entries"][0]["target_domain"], "AE")
            self.assertEqual(universe["entries"][0]["status"], "DECLARED")

    def test_rule_specific_manifest_replaces_matching_unresolved_entry(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            recipes = root / "recipes.json"
            specific = root / "rule-specific.json"
            snapshot = build_snapshot(
                {
                    "3.4": [
                        {
                            "core_id": "CORE-AP",
                            "domains": {"Include": ["AP--"]},
                            "datasets": [{"domain_name": "DM"}],
                        },
                        {
                            "core_id": "CORE-OTHER",
                            "domains": {"Include": ["AP--"]},
                            "datasets": [{"domain_name": "DM"}],
                        },
                    ]
                },
                rules_revision="r1",
                source={},
            )
            write_json(snapshot_path, snapshot)
            write_json(classification_path, build_classification(snapshot))
            recipes.write_text(
                json.dumps(
                    {
                        "recipes": [
                            {
                                "recipe_id": "generic-ds",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "DS",
                                "candidate_domains": ["DS"],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            specific.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "scenarios": [
                            {
                                "scenario_id": "R-AP",
                                "sdtmig_version": "3.4",
                                "core_id": "CORE-AP",
                                "target_domain": "APDM",
                                "candidate_domains": ["APDM", "DM"],
                                "fixture_path": "fixtures/apdm",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = build_full_study_artifacts(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                fixture_recipes=recipes,
                output_dir=root / "out",
                rule_specific_manifest_path=specific,
            )
            universe = json.loads(
                (root / "out/rules-derived-full-study-universe.json").read_text()
            )
            by_id = {entry["core_id"]: entry for entry in universe["entries"]}
            self.assertEqual(by_id["CORE-AP"]["target_domain"], "APDM")
            self.assertEqual(by_id["CORE-AP"]["fixture_type"], "rule-specific")
            self.assertEqual(by_id["CORE-OTHER"]["target_domain"], "<UNRESOLVED>")
            self.assertEqual(result["entry_count"], 2)

    def test_expected_inventory_keeps_missing_fixture_as_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = build_snapshot(
                {
                    "3.4": [
                        {
                            "core_id": "CORE-ALL",
                            "domains": {"Include": ["ALL"]},
                            "datasets": [{"domain_name": "DM"}],
                        }
                    ]
                },
                rules_revision="r1",
                source={},
            )
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            recipes = root / "recipes.json"
            inventory = root / "expected-inventory.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, build_classification(snapshot))
            recipes.write_text(
                json.dumps(
                    {
                        "recipes": [
                            {
                                "recipe_id": "only-ae",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "AE",
                                "fixture_path": "fixtures/ae",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            inventory.write_text(
                json.dumps(
                    {
                        "inventory_role": "expected-domain-universe",
                        "domain_inventory": {"3.4": ["AE", "DS"]},
                    }
                ),
                encoding="utf-8",
            )
            build_full_study_artifacts(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                fixture_recipes=recipes,
                expected_domain_inventory_path=inventory,
                output_dir=root / "out",
            )
            universe = json.loads(
                (root / "out/rules-derived-full-study-universe.json").read_text()
            )
            by_target = {entry["target_domain"]: entry for entry in universe["entries"]}
            self.assertEqual(by_target["AE"]["status"], "DECLARED")
            self.assertEqual(by_target["DS"]["status"], "BLOCKED")
            self.assertEqual(
                universe["expected_domain_inventory"]["3.4"], ["AE", "DS"]
            )
            self.assertEqual(
                universe["available_fixture_inventory"]["3.4"], ["AE"]
            )


def result_sha(output: Path) -> str:
    from cdisc_rules_checker.rules_snapshot import sha256_file

    return sha256_file(output / "rules-derived-full-study-universe.json")


if __name__ == "__main__":
    unittest.main()
