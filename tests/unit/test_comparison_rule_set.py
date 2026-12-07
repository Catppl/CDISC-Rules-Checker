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
from scripts.build_sdtm_cross_domain_comparison_set import build_comparison_set


class ComparisonRuleSetTests(unittest.TestCase):
    def test_comparison_set_is_snapshot_driven_and_keeps_excel_optional(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = build_snapshot(
                {
                    "3.4": [
                        {
                            "core_id": "CORE-1",
                            "domains": {"Include": ["DS"]},
                            "datasets": [{"domain_name": "DM"}],
                        },
                        {
                            "core_id": "CORE-2",
                            "domains": {"Include": ["CO"]},
                            "conditions": {"field": "RDOMAIN"},
                        },
                    ]
                },
                rules_revision="r1",
                source={"cache_sha256": "c" * 64},
            )
            classification = build_classification(snapshot)
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            output = root / "comparison-set.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            result = build_comparison_set(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                output_path=output,
            )
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result["entry_count"], 2)
            self.assertEqual(
                payload["source_pipeline"], "rules-snapshot-comparison-set"
            )
            self.assertFalse(payload["excel_evidence_required"])
            by_id = {entry["core_id"]: entry for entry in payload["entries"]}
            self.assertEqual(
                by_id["CORE-1"]["comparison_key"], ["r1", "3.4", "DS", "CORE-1"]
            )
            self.assertIsNone(by_id["CORE-1"]["excel_evidence"])
            self.assertEqual(by_id["CORE-2"]["status"], "READY")

    def test_snapshot_classification_revision_mismatch_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = build_snapshot(
                {"3.4": [{"core_id": "CORE-1", "domains": {"Include": ["DS"]}}]},
                rules_revision="r1",
                source={},
            )
            classification = build_classification(snapshot)
            classification["rules_revision"] = "r2"
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            with self.assertRaisesRegex(ValueError, "revisions"):
                build_comparison_set(
                    snapshot_path=snapshot_path,
                    classification_path=classification_path,
                    output_path=root / "out.json",
                )

    def test_target_patterns_are_unresolved_not_ready_domains(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = build_snapshot(
                {
                    "3.4": [
                        {
                            "core_id": "CORE-PATTERN",
                            "domains": {"Include": ["ALL"]},
                            "datasets": [{"domain_name": "DM"}],
                        }
                    ]
                },
                rules_revision="r1",
                source={},
            )
            classification = build_classification(snapshot)
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            output = root / "comparison-set.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            build_comparison_set(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                output_path=output,
            )
            entries = json.loads(output.read_text(encoding="utf-8"))["entries"]
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["target_domain"], "<UNRESOLVED>")
            self.assertEqual(entries[0]["status"], "UNRESOLVED")

    def test_target_patterns_expand_from_independent_inventory(self) -> None:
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
            classification = build_classification(snapshot)
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            inventory = root / "manifest.json"
            output = root / "comparison-set.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            write_json(
                inventory,
                {
                    "inventory_role": "expected-domain-universe",
                    "expected_domain_inventory": {"3.4": ["AE", "DS"]},
                    "available_fixture_inventory": {"3.4": ["AE"]},
                },
            )
            build_comparison_set(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                output_path=output,
                domain_inventory_path=inventory,
            )
            entries = json.loads(output.read_text(encoding="utf-8"))["entries"]
            self.assertEqual([entry["target_domain"] for entry in entries], ["AE", "DS"])
            self.assertTrue(all(entry["status"] == "READY" for entry in entries))

    def test_fixture_inventory_gap_is_retained_as_blocked_metadata(self) -> None:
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
            manifest = root / "manifest.json"
            inventory = root / "inventory.json"
            output = root / "comparison-set.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, build_classification(snapshot))
            write_json(
                manifest,
                {
                    "entries": [
                        {
                            "sdtmig_version": "3.4",
                            "target_domain": "AE",
                            "core_id": "CORE-ALL",
                            "status": "DECLARED",
                            "fixture_path": "fixtures/ae",
                        },
                        {
                            "sdtmig_version": "3.4",
                            "target_domain": "DS",
                            "core_id": "CORE-ALL",
                            "status": "BLOCKED",
                            "fixture_path": None,
                        },
                    ],
                },
            )
            write_json(
                inventory,
                {
                    "inventory_role": "expected-domain-universe",
                    "domain_inventory": {"3.4": ["AE", "DS"]},
                },
            )
            build_comparison_set(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                domain_inventory_path=inventory,
                fixture_manifest_path=manifest,
                output_path=output,
            )
            entries = json.loads(output.read_text(encoding="utf-8"))["entries"]
            by_target = {entry["target_domain"]: entry for entry in entries}
            self.assertEqual(by_target["DS"]["fixture_declaration_status"], "BLOCKED")
            self.assertEqual(by_target["DS"]["status"], "BLOCKED")
            self.assertIsNone(by_target["DS"]["fixture_path"])

    def test_rule_specific_manifest_expands_only_matching_unresolved_rule(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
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
            classification = build_classification(snapshot)
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            specific = root / "rule-specific.json"
            output = root / "comparison-set.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            specific.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "scenarios": [
                            {
                                "sdtmig_version": "3.4",
                                "core_id": "CORE-AP",
                                "target_domain": "APDM",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            build_comparison_set(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                output_path=output,
                rule_specific_manifest_path=specific,
            )
            entries = json.loads(output.read_text(encoding="utf-8"))["entries"]
            by_id = {entry["core_id"]: entry for entry in entries}
            self.assertEqual(by_id["CORE-AP"]["target_domain"], "APDM")
            self.assertEqual(by_id["CORE-AP"]["fixture_type"], "rule-specific")
            self.assertEqual(by_id["CORE-OTHER"]["target_domain"], "<UNRESOLVED>")

    def test_excluded_domain_rules_expand_from_inventory_without_excluded_patterns(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = build_snapshot(
                {
                    "3.4": [
                        {
                            "core_id": "CORE-EXCLUDE",
                            "domains": {"Exclude": ["SUPP--", "RELREC"]},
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
            inventory = root / "manifest.json"
            output = root / "comparison-set.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            write_json(
                inventory,
                {"domain_inventory": {"3.4": ["AE", "RELREC", "SUPPDM", "DS"]}},
            )
            build_comparison_set(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                output_path=output,
                domain_inventory_path=inventory,
            )
            entries = json.loads(output.read_text(encoding="utf-8"))["entries"]
            self.assertEqual([entry["target_domain"] for entry in entries], ["AE", "DS"])
            self.assertTrue(all(entry["status"] == "READY" for entry in entries))

    def test_static_excluded_domain_rules_expand_from_inventory(self) -> None:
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
            classification = build_classification(snapshot)
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            inventory = root / "manifest.json"
            output = root / "comparison-set.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            write_json(inventory, {"domain_inventory": {"3.4": ["AE", "DM", "DS"]}})
            build_comparison_set(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                output_path=output,
                domain_inventory_path=inventory,
            )
            entries = json.loads(output.read_text(encoding="utf-8"))["entries"]
            self.assertEqual([entry["target_domain"] for entry in entries], ["AE", "DS"])
            self.assertTrue(all(entry["status"] == "READY" for entry in entries))


if __name__ == "__main__":
    unittest.main()
