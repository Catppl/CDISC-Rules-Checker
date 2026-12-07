from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.query_sdtm_cross_domain_core_index import (
    format_evidence_line,
    resolve_index_path,
)


class CoreIndexQueryTests(unittest.TestCase):
    def test_explicit_historical_index_is_supported(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            index = root / "history/core-index.json"
            index.parent.mkdir()
            index.write_text("{}\n", encoding="utf-8")
            self.assertEqual(resolve_index_path(index), index.resolve())

    def test_current_pointer_resolves_the_promoted_core_index(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pointer = root / "resources/rule-evidence/index.json"
            index = root / "resources/rule-evidence/r1/core-index.json"
            index.parent.mkdir(parents=True)
            index.write_text("{}\n", encoding="utf-8")
            pointer.write_text(
                json.dumps(
                    {
                        "active_revision": "r1",
                        "promotion_state": "PROMOTED",
                        "core_index_path": "resources/rule-evidence/r1/core-index.json",
                    }
                ),
                encoding="utf-8",
            )
            self.assertEqual(
                resolve_index_path(None, pointer_path=pointer, root=root),
                index.resolve(),
            )

    def test_current_pointer_must_be_promoted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pointer = root / "resources/rule-evidence/index.json"
            pointer.parent.mkdir(parents=True)
            pointer.write_text(
                json.dumps({"active_revision": "r1", "promotion_state": "PREPARING"}),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "not PROMOTED"):
                resolve_index_path(None, pointer_path=pointer, root=root)

    def test_post_run_entry_without_excel_evidence_is_queryable(self) -> None:
        line = format_evidence_line(
            {
                "sdtmig_version": "3.4",
                "target_domain": "AE",
                "scenario_id": "F-3.4-AE",
                "related_domains": ["DM"],
                "fixture_type": "generic",
                "validation": {"comparison": {"status": "MATCH"}},
            }
        )
        self.assertIn("post-run core-index (no Excel evidence reference)", line)
        self.assertIn("related=DM", line)
        self.assertIn("status=MATCH", line)


if __name__ == "__main__":
    unittest.main()
