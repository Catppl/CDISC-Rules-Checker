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
from scripts.generate_rules_derived_full_study import build_full_study_artifacts
from scripts.validate_rules_evidence_completeness import validate_completeness


class RulesEvidenceRevisionReplayTests(unittest.TestCase):
    def _write_revision(
        self, root: Path, rules: list[dict], revision: str
    ) -> tuple[Path, Path]:
        snapshot = build_snapshot({"3.4": rules}, rules_revision=revision, source={})
        classification = build_classification(snapshot)
        snapshot_path = root / f"{revision}-snapshot.json"
        classification_path = root / f"{revision}-classification.json"
        write_json(snapshot_path, snapshot)
        write_json(classification_path, classification)
        return snapshot_path, classification_path

    def test_current_replay_and_metadata_omission_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base_rule = {
                "core_id": "CORE-1",
                "domains": {"Include": ["DS"]},
                "datasets": [{"domain_name": "DM"}],
            }
            snapshot_path, classification_path = self._write_revision(
                root, [base_rule], "r1"
            )
            comparison_path = root / "comparison.json"
            build_comparison_set(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                output_path=comparison_path,
            )
            gate = validate_completeness(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                comparison_set_path=comparison_path,
                output_path=root / "gate.json",
            )
            self.assertTrue(gate["passed"])

            recipes = root / "recipes.json"
            recipes.write_text(
                json.dumps(
                    {
                        "recipes": [
                            {
                                "recipe_id": "generic",
                                "sdtmig_version": "3.4",
                                "target_domain_pattern": "DS",
                                "candidate_domains": ["DM", "LB"],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            full = build_full_study_artifacts(
                snapshot_path=snapshot_path,
                classification_path=classification_path,
                fixture_recipes=recipes,
                output_dir=root / "full-study",
            )
            self.assertEqual(full["entry_count"], 1)

            # A new eligible rule must enter comparison; reusing the old
            # comparison set is a fail-closed gate failure, even if Excel has
            # no evidence row for it.
            new_snapshot, new_classification = self._write_revision(
                root, [base_rule, {**base_rule, "core_id": "CORE-2"}], "r2"
            )
            old_comparison = json.loads(comparison_path.read_text(encoding="utf-8"))
            old_comparison["rules_revision"] = "r2"
            stale_comparison = root / "stale-comparison.json"
            stale_comparison.write_text(json.dumps(old_comparison), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "completeness gate failed"):
                validate_completeness(
                    snapshot_path=new_snapshot,
                    classification_path=new_classification,
                    comparison_set_path=stale_comparison,
                    output_path=root / "r2-gate.json",
                )

    def test_deleted_rule_cannot_be_hidden_by_stale_classification(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot_path, classification_path = self._write_revision(
                root,
                [{"core_id": "CORE-1", "domains": {"Include": ["DS"]}}],
                "r1",
            )
            classification = json.loads(classification_path.read_text())
            classification["entries"] = []
            classification_path.write_text(json.dumps(classification), encoding="utf-8")
            comparison_path = root / "comparison.json"
            write_json(comparison_path, {"rules_revision": "r1", "entries": []})
            with self.assertRaisesRegex(ValueError, "ID mismatch"):
                validate_completeness(
                    snapshot_path=snapshot_path,
                    classification_path=classification_path,
                    comparison_set_path=comparison_path,
                    output_path=root / "gate.json",
                )


if __name__ == "__main__":
    unittest.main()
