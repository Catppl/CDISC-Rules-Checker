from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.promote_rules_evidence import PromotionExecutor, canonical, sha256


class PromotionTests(unittest.TestCase):
    def _setup(self, root: Path) -> tuple[Path, Path, str]:
        (root / "resources/rule-evidence").mkdir(parents=True)
        (root / "resources/active.json").write_text(
            '{"revision":"old"}\n', encoding="utf-8"
        )
        (root / "resources/rule-evidence/index.json").write_text(
            json.dumps({"active_revision": "old"}), encoding="utf-8"
        )
        (root / "staging").mkdir()
        source = root / "staging/new.json"
        source.write_text('{"revision":"new"}\n', encoding="utf-8")
        revision = "new-revision"
        manifest = root / "staging/promotion-manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "rules_revision": revision,
                    "artifacts": [
                        {
                            "role": "active-dependency-json",
                            "source": "staging/new.json",
                            "destination": "resources/active.json",
                            "sha256": sha256(source),
                            "required": True,
                            "artifact_revision": revision,
                        },
                        {
                            "role": "revision-dependency-json",
                            "source": "staging/new.json",
                            "destination": f"resources/rule-evidence/{revision}/dependency.json",
                            "sha256": sha256(source),
                            "required": True,
                            "artifact_revision": revision,
                        },
                    ],
                    "current_pointer": {
                        "destination": "resources/rule-evidence/index.json",
                        "expected_active_revision": "old",
                        "new_active_revision": revision,
                    },
                }
            ),
            encoding="utf-8",
        )
        return manifest, source, revision

    def test_success_switches_pointer_only_after_artifacts_are_valid(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, _, revision = self._setup(root)
            pointer = PromotionExecutor(root).promote(manifest)
            self.assertEqual(pointer["active_revision"], revision)
            self.assertEqual(
                json.loads((root / "resources/active.json").read_text())["revision"],
                "new",
            )
            self.assertEqual(
                json.loads((root / "resources/rule-evidence/index.json").read_text())[
                    "active_revision"
                ],
                revision,
            )
            journal = json.loads(
                (root / "resources/rule-evidence/promotion-journal.json").read_text()
            )
            active_record = next(
                record
                for record in journal["active_paths"]
                if record["destination"] == "resources/active.json"
            )
            self.assertNotEqual(active_record["old_sha256"], active_record["new_sha256"])

    def test_external_staging_sources_are_allowed_only_under_declared_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as staging_directory:
            root = Path(directory)
            manifest, _, revision = self._setup(root)
            external = Path(staging_directory) / "new.json"
            external.write_text('{"revision":"new"}\n', encoding="utf-8")
            payload = json.loads(manifest.read_text(encoding="utf-8"))
            payload["source_staging_path"] = staging_directory
            for artifact in payload["artifacts"]:
                artifact["source"] = str(external)
                artifact["sha256"] = sha256(external)
            manifest.write_text(json.dumps(payload), encoding="utf-8")

            pointer = PromotionExecutor(root).promote(manifest)
            self.assertEqual(pointer["active_revision"], revision)
            self.assertEqual(
                json.loads((root / "resources/active.json").read_text())["revision"],
                "new",
            )

    def test_external_source_outside_declared_staging_root_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as staging_directory:
            root = Path(directory)
            manifest, source, _ = self._setup(root)
            payload = json.loads(manifest.read_text(encoding="utf-8"))
            payload["source_staging_path"] = staging_directory
            payload["artifacts"][0]["source"] = str(source.resolve())
            manifest.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "escapes declared staging path"):
                PromotionExecutor(root).promote(manifest)

    def test_active_replacement_failure_restores_old_file_before_pointer_switch(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, _, _ = self._setup(root)
            executor = PromotionExecutor(root)
            original = executor._copy_atomic

            def fail_active(source: Path, destination: Path) -> None:
                if destination.name == "active.json":
                    raise OSError("injected active replacement failure")
                original(source, destination)

            executor._copy_atomic = fail_active  # type: ignore[method-assign]
            with self.assertRaisesRegex(OSError, "injected"):
                executor.promote(manifest)
            self.assertEqual(
                json.loads((root / "resources/active.json").read_text())["revision"],
                "old",
            )
            self.assertEqual(
                json.loads((root / "resources/rule-evidence/index.json").read_text())[
                    "active_revision"
                ],
                "old",
            )

    def test_wrong_sha_fails_without_switching_pointer(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, _, _ = self._setup(root)
            payload = json.loads(manifest.read_text())
            payload["artifacts"][0]["sha256"] = "0" * 64
            manifest.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                PromotionExecutor(root).promote(manifest)
            self.assertEqual(
                json.loads((root / "resources/rule-evidence/index.json").read_text())[
                    "active_revision"
                ],
                "old",
            )
            self.assertEqual(
                json.loads((root / "resources/active.json").read_text())["revision"],
                "old",
            )

    def test_blocked_promotion_gate_is_authoritative(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, _, _ = self._setup(root)
            payload = json.loads(manifest.read_text())
            payload["promotion_allowed"] = False
            payload["promotion_gate"] = {
                "status": "BLOCKED",
                "blockers": ["candidate workbook has UNCOVERED evidence"],
            }
            manifest.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "candidate workbook"):
                PromotionExecutor(root).promote(manifest)
            self.assertEqual(
                json.loads((root / "resources/rule-evidence/index.json").read_text())[
                    "active_revision"
                ],
                "old",
            )

    def test_recovery_rolls_forward_after_pointer_switch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, _, revision = self._setup(root)
            executor = PromotionExecutor(root)
            executor.promote(manifest)
            journal = json.loads(executor.journal_path.read_text())
            journal["state"] = "READY_TO_COMMIT"
            executor.journal_path.write_bytes(canonical(journal) + b"\n")
            self.assertEqual(executor.recover(), "ROLLED_FORWARD")
            self.assertEqual(
                json.loads((root / "resources/rule-evidence/index.json").read_text())[
                    "active_revision"
                ],
                revision,
            )

    def test_next_promotion_reconciles_incomplete_journal_before_writing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, _, revision = self._setup(root)
            executor = PromotionExecutor(root)
            executor.promote(manifest)
            journal = json.loads(executor.journal_path.read_text())
            journal["state"] = "READY_TO_COMMIT"
            executor.journal_path.write_bytes(canonical(journal) + b"\n")

            # A second promotion must reconcile the first committed pointer
            # before it starts, rather than treating the stale journal as a
            # reason to restore old active compatibility files.
            self.assertEqual(executor.recover(), "ROLLED_FORWARD")
            self.assertEqual(
                json.loads(executor.journal_path.read_text())["state"], "COMMITTED"
            )
            self.assertEqual(
                json.loads((root / "resources/rule-evidence/index.json").read_text())[
                    "active_revision"
                ],
                revision,
            )

    def test_roll_forward_refuses_corrupt_new_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, _, _ = self._setup(root)
            executor = PromotionExecutor(root)
            executor.promote(manifest)
            pointer = json.loads(executor.pointer_path.read_text())
            active = root / pointer["artifacts"]["active-dependency-json"]["path"]
            active.write_text('{"revision":"corrupt"}\n', encoding="utf-8")
            journal = json.loads(executor.journal_path.read_text())
            journal["state"] = "READY_TO_COMMIT"
            executor.journal_path.write_bytes(canonical(journal) + b"\n")
            with self.assertRaisesRegex(ValueError, "wrong SHA"):
                executor.recover()
            self.assertEqual(
                json.loads(executor.journal_path.read_text())["state"],
                "READY_TO_COMMIT",
            )


if __name__ == "__main__":
    unittest.main()
