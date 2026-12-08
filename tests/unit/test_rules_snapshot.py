from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from cdisc_rules_checker.rules_snapshot import (
    build_classification,
    build_snapshot,
    validate_snapshot_classification,
)


def _rule(core_id: str, **fields: object) -> dict[str, object]:
    return {"core_id": core_id, "description": core_id, **fields}


class RulesSnapshotTests(unittest.TestCase):
    def test_classifies_static_dynamic_and_non_cross_domain_rules(self) -> None:
        snapshot = build_snapshot(
            {
                "3.4": [
                    _rule(
                        "CORE-000034",
                        domains={"Include": ["DS"]},
                        datasets=[{"domain_name": "DM", "match_key": ["USUBJID"]}],
                    ),
                    _rule(
                        "CORE-000017",
                        domains={"Include": ["CO"]},
                        conditions={"target": "RDOMAIN"},
                    ),
                    _rule("CORE-000001", domains={"Include": ["IE"]}),
                ]
            },
            rules_revision="r1",
            source={"cache_sha256": "c" * 64},
        )
        classification = build_classification(snapshot)
        by_id = {entry["core_id"]: entry for entry in classification["entries"]}
        self.assertEqual(
            by_id["CORE-000034"]["classification"], "CROSS_DOMAIN_EVIDENCE"
        )
        self.assertEqual(by_id["CORE-000034"]["related_domains"], ["DM"])
        self.assertEqual(by_id["CORE-000017"]["classification"], "DYNAMIC")
        self.assertEqual(by_id["CORE-000001"]["classification"], "NON_CROSS_DOMAIN")

    def test_snapshot_and_classification_ids_cannot_drift(self) -> None:
        snapshot = build_snapshot(
            {"3.2": [_rule("CORE-1")]},
            rules_revision="r1",
            source={},
        )
        classification = build_classification(snapshot)
        validate_snapshot_classification(snapshot, classification)
        classification["entries"].clear()
        with self.assertRaisesRegex(ValueError, "ID mismatch"):
            validate_snapshot_classification(snapshot, classification)

    def test_excluded_domains_form_an_inventory_expandable_target_pattern(self) -> None:
        snapshot = build_snapshot(
            {
                "3.4": [
                    _rule(
                        "CORE-EXCLUDE",
                        domains={"Exclude": ["DM", "TV"]},
                        datasets=[{"domain_name": "DM", "match_key": ["USUBJID"]}],
                    )
                ]
            },
            rules_revision="r1",
            source={},
        )
        entry = build_classification(snapshot)["entries"][0]
        self.assertEqual(entry["classification"], "CROSS_DOMAIN_EVIDENCE")
        self.assertTrue(entry["comparison_eligible"])
        self.assertEqual(entry["target_domains"], [])
        self.assertEqual(entry["target_domain_pattern"], "ALL EXCEPT DM, TV")
        self.assertEqual(entry["domain_exclusions"], ["DM", "TV"])

    def test_same_target_dataset_is_not_cross_domain_evidence(self) -> None:
        snapshot = build_snapshot(
            {
                "3.4": [
                    _rule(
                        "CORE-SELF",
                        domains={"Include": ["EX"]},
                        datasets=[{"domain_name": "EX"}],
                    )
                ]
            },
            rules_revision="r1",
            source={},
        )
        entry = build_classification(snapshot)["entries"][0]
        self.assertEqual(entry["classification"], "NON_CROSS_DOMAIN")
        self.assertFalse(entry["comparison_eligible"])
        self.assertEqual(entry["reason"], "Dataset references only the target domain.")

    def test_all_target_rule_exposes_condition_dataset_as_global_context(self) -> None:
        snapshot = build_snapshot(
            {
                "3.4": [
                    _rule(
                        "CORE-000739",
                        domains={"Include": ["ALL"]},
                        description="Raise an error when EX dataset is not present.",
                        conditions={
                            "all": [
                                {
                                    "name": "get_dataset",
                                    "operator": "not_exists",
                                    "value": {"target": "EX"},
                                }
                            ]
                        },
                    ),
                    _rule(
                        "CORE-VARIABLE",
                        domains={"Include": ["ALL"]},
                        description="Raise an error when EPOCH is not present.",
                        conditions={
                            "all": [
                                {
                                    "name": "get_dataset",
                                    "operator": "not_exists",
                                    "value": {"target": "EPOCH"},
                                }
                            ]
                        },
                    ),
                ]
            },
            rules_revision="r1",
            source={},
        )
        entries = {
            entry["core_id"]: entry
            for entry in build_classification(snapshot)["entries"]
        }
        self.assertEqual(entries["CORE-000739"]["classification"], "CROSS_DOMAIN_EVIDENCE")
        self.assertTrue(entries["CORE-000739"]["comparison_eligible"])
        self.assertEqual(entries["CORE-000739"]["global_context_domains"], ["EX"])
        self.assertEqual(entries["CORE-000739"]["related_domains"], ["EX"])
        self.assertEqual(entries["CORE-VARIABLE"]["global_context_domains"], [])
        self.assertEqual(entries["CORE-VARIABLE"]["classification"], "NON_CROSS_DOMAIN")

    def test_all_target_rule_exposes_standard_domain_class_context(self) -> None:
        snapshot = build_snapshot(
            {
                "3.4": [
                    _rule(
                        "CORE-002056",
                        domains={"Include": ["ALL"]},
                        description=(
                            "All trial design model datasets as listed in the "
                            "corresponding IG are present in the submission."
                        ),
                        operations=[
                            {
                                "id": "$trial_design_domains",
                                "operator": "standard_domains",
                                "domain_class": "TRIAL DESIGN",
                            },
                            {
                                "id": "$missing_trial_design_domains",
                                "operator": "minus",
                                "name": "$trial_design_domains",
                                "subtract": "$dataset_names",
                            },
                        ],
                        conditions={
                            "all": [
                                {
                                    "name": "get_dataset",
                                    "operator": "non_empty",
                                    "value": {
                                        "target": "$missing_trial_design_domains"
                                    },
                                }
                            ]
                        },
                    )
                ]
            },
            rules_revision="r1",
            source={},
        )
        entry = build_classification(snapshot)["entries"][0]
        self.assertEqual(entry["classification"], "CROSS_DOMAIN_EVIDENCE")
        self.assertTrue(entry["comparison_eligible"])
        self.assertEqual(entry["global_context_domain_classes"], ["TRIAL DESIGN"])
        self.assertEqual(entry["global_context_domains"], [])

    def test_duplicate_core_id_and_missing_core_id_fail_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, "Duplicate CORE ID"):
            build_snapshot(
                {"3.2": [_rule("CORE-1"), _rule("CORE-1")]},
                rules_revision="r1",
                source={},
            )
        with self.assertRaisesRegex(ValueError, "without CORE ID"):
            build_snapshot(
                {"3.2": [{"description": "invalid"}]},
                rules_revision="r1",
                source={},
            )

    def test_serialized_artifacts_are_deterministic(self) -> None:
        rules = {
            "3.4": [_rule("CORE-2"), _rule("CORE-1")],
            "3.2": [_rule("CORE-3")],
        }
        first = build_snapshot(rules, rules_revision="r1", source={"x": 1})
        second = build_snapshot(rules, rules_revision="r1", source={"x": 1})
        self.assertEqual(
            json.dumps(first, sort_keys=True, separators=(",", ":")),
            json.dumps(second, sort_keys=True, separators=(",", ":")),
        )

    def test_write_outputs_are_reopenable(self) -> None:
        snapshot = build_snapshot(
            {"3.4": [_rule("CORE-1", datasets=[{"domain_name": "DM"}])]},
            rules_revision="r1",
            source={},
        )
        classification = build_classification(snapshot)
        with tempfile.TemporaryDirectory() as directory:
            snapshot_path = Path(directory) / "rules-snapshot.json"
            classification_path = Path(directory) / "rules-classification.json"
            snapshot_path.write_text(
                json.dumps(snapshot, sort_keys=True), encoding="utf-8"
            )
            classification_path.write_text(
                json.dumps(classification, sort_keys=True), encoding="utf-8"
            )
            reopened_snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
            reopened_classification = json.loads(
                classification_path.read_text(encoding="utf-8")
            )
        validate_snapshot_classification(reopened_snapshot, reopened_classification)
        self.assertEqual(reopened_classification["summary"]["total"], 1)


if __name__ == "__main__":
    unittest.main()
