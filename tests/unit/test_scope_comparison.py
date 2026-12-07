from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.compare_sdtm_cross_domain_scopes import build_comparison


def outcome(status: str, reason: str = "", issues: list[dict] | None = None) -> dict:
    return {"status": status, "skip_reason": reason, "target_issues": issues or []}


class ScopeComparisonTests(unittest.TestCase):
    def _run_single_outcome_comparison(
        self, mapped_status: str, full_status: str
    ) -> dict:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            comparison_path = root / "comparison.json"
            actual_path = root / "actual.json"
            comparison_path.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "entries": [
                            {
                                "sdtmig_version": "3.4",
                                "target_domain": "DS",
                                "core_id": "CORE-1",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            actual_path.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "results": [
                            {
                                "scenario_id": "G-3.4-DS",
                                "sdtmig_version": "3.4",
                                "target_domain": "DS",
                                "scopes": [
                                    {
                                        "scope": "mapped-context",
                                        "core_outcomes": {
                                            "CORE-1": outcome(mapped_status)
                                        },
                                    },
                                    {
                                        "scope": "full-study",
                                        "core_outcomes": {
                                            "CORE-1": outcome(full_status)
                                        },
                                    },
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            return build_comparison(
                comparison_set_path=comparison_path,
                actual_results_path=actual_path,
                output_path=root / "out.json",
            )

    def test_execution_error_is_blocked_even_without_target_issues(self) -> None:
        result = self._run_single_outcome_comparison(
            "EXECUTION ERROR", "EXECUTION ERROR"
        )
        self.assertEqual(result["summary"], {"BLOCKED": 1})
        self.assertEqual(result["unexplained"], 1)

    def test_mixed_execution_error_and_success_is_blocked(self) -> None:
        result = self._run_single_outcome_comparison("EXECUTION ERROR", "SUCCESS")
        self.assertEqual(result["summary"], {"BLOCKED": 1})
        self.assertEqual(result["unexplained"], 1)

    def test_explicit_failure_status_vocabulary_is_blocked(self) -> None:
        for status in ("ERROR", "FAILED", "EXECUTION ERROR", ""):
            with self.subTest(status=status):
                result = self._run_single_outcome_comparison(status, status)
                self.assertEqual(result["summary"], {"BLOCKED": 1})
                self.assertEqual(result["unexplained"], 1)

    def test_classifies_match_expected_difference_and_difference(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            comparison_set = {
                "rules_revision": "r1",
                "entries": [
                    {
                        "sdtmig_version": "3.4",
                        "target_domain": "DS",
                        "core_id": "CORE-1",
                        "comparison_key": ["r1", "3.4", "DS", "CORE-1"],
                    },
                    {
                        "sdtmig_version": "3.4",
                        "target_domain": "AE",
                        "core_id": "CORE-2",
                        "comparison_key": ["r1", "3.4", "AE", "CORE-2"],
                    },
                ],
            }
            issue = {"core_id": "CORE-1", "dataset": "DS", "row": 1, "usubjid": "P01"}
            actual = {
                "rules_revision": "r1",
                "results": [
                    {
                        "scenario_id": "G-3.4-DS",
                        "sdtmig_version": "3.4",
                        "target_domain": "DS",
                        "scopes": [
                            {
                                "scope": "target-only",
                                "core_outcomes": {
                                    "CORE-1": outcome("SKIPPED", "missing DM")
                                },
                            },
                            {
                                "scope": "mapped-context",
                                "core_outcomes": {
                                    "CORE-1": outcome("ISSUE REPORTED", issues=[issue])
                                },
                            },
                            {
                                "scope": "full-study",
                                "core_outcomes": {
                                    "CORE-1": outcome("ISSUE REPORTED", issues=[issue])
                                },
                            },
                        ],
                    },
                    {
                        "scenario_id": "G-3.4-AE",
                        "sdtmig_version": "3.4",
                        "target_domain": "AE",
                        "scopes": [
                            {
                                "scope": "mapped-context",
                                "core_outcomes": {"CORE-2": outcome("SUCCESS")},
                            },
                            {
                                "scope": "full-study",
                                "core_outcomes": {
                                    "CORE-2": outcome(
                                        "ISSUE REPORTED",
                                        issues=[
                                            {
                                                "core_id": "CORE-2",
                                                "dataset": "AE",
                                                "row": 1,
                                                "usubjid": "P01",
                                            }
                                        ],
                                    )
                                },
                            },
                        ],
                    },
                ],
            }
            comparison_path = root / "comparison-set.json"
            actual_path = root / "actual.json"
            output = root / "normalized.json"
            comparison_path.write_text(json.dumps(comparison_set), encoding="utf-8")
            actual_path.write_text(json.dumps(actual), encoding="utf-8")
            result = build_comparison(
                comparison_set_path=comparison_path,
                actual_results_path=actual_path,
                output_path=output,
            )
            self.assertEqual(
                result["summary"],
                {"DIFFERENCE": 1, "EXPECTED_CONTEXT_DIFFERENCE": 1},
            )
            rows = json.loads(output.read_text())["entries"]
            by_id = {row["core_id"]: row for row in rows}
            self.assertEqual(
                by_id["CORE-1"]["actual"]["mapped-context"]["target_issue_identity"],
                [["CORE-1", "DS", 1, "P01"]],
            )
            self.assertEqual(result["unexplained"], 1)

    def test_missing_scope_is_not_pass(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            comparison_path = root / "comparison.json"
            actual_path = root / "actual.json"
            comparison_path.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "entries": [
                            {
                                "sdtmig_version": "3.4",
                                "target_domain": "DS",
                                "core_id": "CORE-1",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            actual_path.write_text(
                json.dumps({"rules_revision": "r1", "results": []}), encoding="utf-8"
            )
            result = build_comparison(
                comparison_set_path=comparison_path,
                actual_results_path=actual_path,
                output_path=root / "out.json",
            )
            self.assertEqual(result["summary"], {"UNCOVERED": 1})

    def test_missing_expected_fixture_is_blocked_not_uncovered_pass(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            comparison_path = root / "comparison.json"
            actual_path = root / "actual.json"
            comparison_path.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "entries": [
                            {
                                "sdtmig_version": "3.4",
                                "target_domain": "AG",
                                "core_id": "CORE-1",
                                "fixture_declaration_status": "BLOCKED",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            actual_path.write_text(
                json.dumps({"rules_revision": "r1", "results": []}),
                encoding="utf-8",
            )
            result = build_comparison(
                comparison_set_path=comparison_path,
                actual_results_path=actual_path,
                output_path=root / "out.json",
            )
            self.assertEqual(result["summary"], {"BLOCKED": 1})
            self.assertEqual(result["unexplained"], 1)

    def test_row_offset_with_same_issue_fields_is_explainable(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            issue_mapped = {
                "core_id": "CORE-1",
                "dataset": "PP",
                "row": 7,
                "usubjid": "None",
                "variables": ["DOMAIN"],
                "values": ["PP"],
            }
            issue_full = {**issue_mapped, "row": 11}
            comparison_path = root / "comparison.json"
            actual_path = root / "actual.json"
            comparison_path.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "entries": [
                            {
                                "sdtmig_version": "3.4",
                                "target_domain": "PP",
                                "core_id": "CORE-1",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            actual_path.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "results": [
                            {
                                "scenario_id": "G-3.4-PP",
                                "sdtmig_version": "3.4",
                                "target_domain": "PP",
                                "scopes": [
                                    {
                                        "scope": "mapped-context",
                                        "core_outcomes": {
                                            "CORE-1": outcome(
                                                "ISSUE REPORTED", issues=[issue_mapped]
                                            )
                                        },
                                    },
                                    {
                                        "scope": "full-study",
                                        "core_outcomes": {
                                            "CORE-1": outcome(
                                                "ISSUE REPORTED", issues=[issue_full]
                                            )
                                        },
                                    },
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = build_comparison(
                comparison_set_path=comparison_path,
                actual_results_path=actual_path,
                output_path=root / "out.json",
            )
            self.assertEqual(result["summary"], {"EXPECTED_CONTEXT_DIFFERENCE": 1})
            self.assertEqual(result["unexplained"], 0)


if __name__ == "__main__":
    unittest.main()
