from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import patch

from cdisc_rules_checker.domain_validation import DependencyCatalog
from scripts.run_rules_evidence_scopes import (
    _compare_target_behavior,
    _group_manifest_entries,
    _mapped_domains,
)


class RulesEvidenceScopesTests(unittest.TestCase):
    def test_manifest_entries_are_grouped_without_losing_core_ids(self) -> None:
        grouped = _group_manifest_entries(
            [
                {
                    "sdtmig_version": "3.4",
                    "target_domain": "AE",
                    "scenario_id": "G-3.4-AE",
                    "fixture_path": "tests/fixtures/G-3.4-AE",
                    "core_id": "CORE-2",
                    "status": "PENDING_REOPEN",
                },
                {
                    "sdtmig_version": "3.4",
                    "target_domain": "AE",
                    "scenario_id": "G-3.4-AE",
                    "fixture_path": "tests/fixtures/G-3.4-AE",
                    "core_id": "CORE-1",
                    "status": "PENDING_REOPEN",
                },
            ]
        )
        self.assertEqual(len(grouped), 1)
        self.assertEqual(grouped[0]["core_ids"], ["CORE-1", "CORE-2"])

    def test_mapped_domains_come_from_dependency_json_not_full_study(self) -> None:
        catalog = DependencyCatalog(
            "r1",
            {"3.4": {"AE": {"related": {"DM": {}, "SUPP--": {}}}}},
        )
        self.assertEqual(
            _mapped_domains(catalog, "3.4", "AE", {"AE", "DM", "SUPPAE", "LB"}),
            ["AE", "DM", "SUPPAE"],
        )

    def test_dynamic_mapped_domains_use_relationship_preview(self) -> None:
        catalog = DependencyCatalog(
            "r1", {"3.4": {"RELREC": {"related": {}, "dynamic": True}}}
        )
        with patch("scripts.run_rules_evidence_scopes.resolve_preview") as preview:
            preview.return_value.related = frozenset({"AE"})
            self.assertEqual(
                _mapped_domains(
                    catalog,
                    "3.4",
                    "RELREC",
                    {"RELREC", "AE", "LB"},
                    fixture=Path("fixture"),
                    read_relationships=object(),
                ),
                ["AE", "RELREC"],
            )
            preview.assert_called_once()

    def test_native_status_difference_is_not_target_difference(self) -> None:
        mapped = {
            "status": "COMPLETED",
            "core_outcomes": {
                "CORE-1": {
                    "status": "SKIPPED",
                    "skip_reason": "missing context",
                    "target_issues": [],
                }
            },
        }
        full = {
            "status": "COMPLETED",
            "core_outcomes": {
                "CORE-1": {
                    "status": "SUCCESS",
                    "skip_reason": "",
                    "target_issues": [],
                }
            },
        }
        self.assertEqual(
            _compare_target_behavior(mapped, full, ["CORE-1"]),
            ("PASS_WITH_NATIVE_REASON_DIFFERENCE", ["CORE-1"]),
        )


if __name__ == "__main__":
    unittest.main()
