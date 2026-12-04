from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cdisc_rules_checker.release_manifest import (
    ReleaseManifestError,
    find_release_manifest,
    load_release_manifest,
)


class ReleaseManifestTests(unittest.TestCase):
    def _write_manifest(self, root: Path, *, arguments: list[str]) -> Path:
        core = root / "_internal" / "core"
        rules = core / "resources" / "cache"
        rules.mkdir(parents=True)
        (core / "core.py").write_text("print('1.0.0')\n", encoding="utf-8")
        (core / "requirements.txt").write_text("pgserver==0.1.4\n", encoding="utf-8")
        (rules / "rule.txt").write_text("approved\n", encoding="utf-8")
        catalog = root / "_internal" / "resources" / "core-rule-catalog.json"
        catalog.parent.mkdir(parents=True)
        catalog.write_text("{}\n", encoding="utf-8")
        executable = root / "CDISC-Rules-Checker.exe"
        executable.write_bytes(b"standalone executable")
        manifest = root / "release-manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "component": "cdisc-rules-checker",
                    "distribution": "standalone",
                    "engine_version": "1.0.0",
                    "target_platform": "windows-11-x64",
                    "validation_available": True,
                    "executable": executable.name,
                    "executable_sha256": hashlib.sha256(
                        executable.read_bytes()
                    ).hexdigest(),
                    "rule_catalog": "_internal/resources/core-rule-catalog.json",
                    "rules_path": "_internal/core/resources/cache",
                    "rules_sha256": _tree_digest(rules),
                    "arguments": arguments,
                }
            ),
            encoding="utf-8",
        )
        return manifest

    def test_relative_paths_are_resolved_from_manifest_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = self._write_manifest(
                root,
                arguments=[
                    "--core-root",
                    "_internal/core",
                    "--rule-catalog",
                    "_internal/resources/core-rule-catalog.json",
                    "--rules-revision",
                    "approved-r1",
                ],
            )
            loaded = load_release_manifest(manifest)
            self.assertEqual(loaded.resolved_arguments[0], "--core-root")
            self.assertEqual(
                Path(loaded.resolved_arguments[1]),
                (root / "_internal" / "core").resolve(),
            )

    def test_missing_or_tampered_executable_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = self._write_manifest(root, arguments=[])
            (root / "CDISC-Rules-Checker.exe").write_bytes(b"changed")
            with self.assertRaisesRegex(ReleaseManifestError, "executable"):
                load_release_manifest(manifest)

    def test_manifest_cannot_escape_package_for_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = self._write_manifest(root, arguments=[])
            payload = json.loads(manifest.read_text(encoding="utf-8"))
            payload["rule_catalog"] = "../outside.json"
            manifest.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ReleaseManifestError, "escapes"):
                load_release_manifest(manifest)

    def test_manifest_cannot_escape_package_through_arguments(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = self._write_manifest(
                root,
                arguments=["--core-root", "../outside"],
            )
            with self.assertRaisesRegex(ReleaseManifestError, "escapes"):
                load_release_manifest(manifest)

    def test_source_entrypoint_has_no_implicit_manifest(self) -> None:
        with patch.dict(
            os.environ,
            {"CDISC_RULES_CHECKER_RELEASE_MANIFEST": ""},
            clear=False,
        ):
            self.assertIsNone(find_release_manifest())


def _tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.is_file():
            relative = path.relative_to(root).as_posix().encode("utf-8")
            digest.update(len(relative).to_bytes(8, "big"))
            digest.update(relative)
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


if __name__ == "__main__":
    unittest.main()
