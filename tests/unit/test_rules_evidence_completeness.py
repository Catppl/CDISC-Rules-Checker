from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cdisc_rules_checker.rules_snapshot import (
    build_classification,
    build_snapshot,
    write_json,
)
from scripts.build_sdtm_cross_domain_comparison_set import build_comparison_set
from scripts.validate_rules_evidence_completeness import validate_completeness


class RulesEvidenceCompletenessTests(unittest.TestCase):
    def test_gate_passes_when_every_eligible_snapshot_key_is_present(self) -> None:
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
                        {"core_id": "CORE-2", "domains": {"Include": ["DM"]}},
                    ]
                },
                rules_revision="r1",
                source={},
            )
            classification = build_classification(snapshot)
            snapshot_path = root / "snapshot.json"
            classification_path = root / "classification.json"
            comparison_path = root / "comparison.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            build_comparison_set(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                output_path=comparison_path,
            )
            report = validate_completeness(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                comparison_set_path=comparison_path,
                output_path=root / "gate.json",
            )
            self.assertTrue(report["passed"])
            self.assertNotIn("comparison_expected_key_count", report)
            self.assertEqual(report["comparison_actual_key_count"], 1)
            self.assertEqual(report["eligible_rule_id_count"], 1)

    def test_gate_rejects_classification_and_comparison_revision_mismatches(self) -> None:
        for classification_revision, comparison_revision in (
            ("r1", "r2"),
            ("r2", "r1"),
        ):
            with self.subTest(
                classification=classification_revision,
                comparison=comparison_revision,
            ), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                snapshot = build_snapshot(
                    {"3.4": [{"core_id": "CORE-1", "domains": {"Include": ["DS"]}}]},
                    rules_revision="r1",
                    source={},
                )
                classification = build_classification(snapshot)
                classification["rules_revision"] = classification_revision
                comparison = {
                    "rules_revision": comparison_revision,
                    "entries": [],
                }
                snapshot_path = root / "snapshot.json"
                classification_path = root / "classification.json"
                comparison_path = root / "comparison.json"
                write_json(snapshot_path, snapshot)
                write_json(classification_path, classification)
                write_json(comparison_path, comparison)
                with self.assertRaisesRegex(ValueError, "revisions"):
                    validate_completeness(
                        snapshot_path=snapshot_path,
                        classification_path=classification_path,
                        comparison_set_path=comparison_path,
                        output_path=root / "gate.json",
                    )

    def test_gate_fails_when_comparison_key_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = build_snapshot(
                {
                    "3.4": [
                        {
                            "core_id": "CORE-1",
                            "domains": {"Include": ["DS"]},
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
            comparison_path = root / "comparison.json"
            write_json(snapshot_path, snapshot)
            write_json(classification_path, classification)
            write_json(
                comparison_path,
                {"rules_revision": "r1", "entries": []},
            )
            with self.assertRaisesRegex(ValueError, "completeness gate failed"):
                validate_completeness(
                    snapshot_path=snapshot_path,
                    classification_path=classification_path,
                    comparison_set_path=comparison_path,
                    output_path=root / "gate.json",
                )


if __name__ == "__main__":
    unittest.main()
