from __future__ import annotations

import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = PROJECT_ROOT / ".github" / "workflows" / "windows-release.yml"


class WindowsReleaseWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.workflow = WORKFLOW.read_text(encoding="utf-8")

    def test_release_workflow_is_tag_only_and_requires_write_permission(self) -> None:
        self.assertIn('tags:\n      - "v*"', self.workflow)
        self.assertIn("permissions:\n  contents: write", self.workflow)
        self.assertIn("^v\\d+\\.\\d+\\.\\d+$", self.workflow)

    def test_release_reuses_build_and_publishes_checksum_bound_assets(self) -> None:
        self.assertIn(".\\scripts\\build_windows.ps1", self.workflow)
        self.assertIn("dist\\SHA256SUMS.txt", self.workflow)
        self.assertIn("gh release create", self.workflow)
        self.assertIn("CDISC-Rules-Checker-Windows-x64.zip", self.workflow)
        self.assertIn('".\\dist\\SHA256SUMS.txt"', self.workflow)

    def test_release_notes_include_source_and_hash_provenance(self) -> None:
        for marker in (
            "$env:GITHUB_REF_NAME",
            "$env:GITHUB_SHA",
            "$actual",
            "$env:GITHUB_SERVER_URL/$env:GITHUB_REPOSITORY/actions/runs/$env:GITHUB_RUN_ID",
        ):
            self.assertIn(marker, self.workflow)


if __name__ == "__main__":
    unittest.main()
