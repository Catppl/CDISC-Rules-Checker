from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cdisc_rules_checker.release_manifest import load_release_manifest
from scripts.release_bundle import write_manifest


class ReleaseBundleTests(unittest.TestCase):
    def test_write_manifest_creates_a_loadable_standalone_contract(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            bundle = Path(temporary)
            core = bundle / "_internal" / "core"
            rules = core / "resources" / "cache"
            rules.mkdir(parents=True)
            (core / "core.py").write_text("print('1.0.0')\n", encoding="utf-8")
            (core / "requirements.txt").write_text(
                "pgserver==0.1.4\n", encoding="utf-8"
            )
            (rules / "rule.txt").write_text("approved\n", encoding="utf-8")
            catalog = bundle / "_internal" / "resources" / "core-rule-catalog.json"
            catalog.parent.mkdir(parents=True)
            catalog.write_text("{}\n", encoding="utf-8")
            (bundle / "CDISC-Rules-Checker.exe").write_bytes(b"standalone executable")

            manifest_path = write_manifest(bundle, "v1.0.0-test")
            manifest = load_release_manifest(manifest_path)

            self.assertEqual(manifest.payload["distribution"], "standalone")
            self.assertEqual(manifest.payload["rules_revision"], "v1.0.0-test")
            self.assertIn(str(core.resolve()), manifest.resolved_arguments)


if __name__ == "__main__":
    unittest.main()
