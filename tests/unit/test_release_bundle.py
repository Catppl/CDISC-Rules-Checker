from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from cdisc_rules_checker.release_manifest import load_release_manifest
from cdisc_rules_checker.rule_catalog import RuleCatalog
from cdisc_rules_checker.rules_snapshot import sha256_tree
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
            catalog.write_text(
                json.dumps(
                    {
                        "entries": [
                            {
                                "core_id": "CORE-000701",
                                "standard": "SDTMIG",
                                "standard_version": "3.4",
                                "rules_revision": "v1.0.0-test",
                                "rules_sha256": sha256_tree(rules),
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            loaded_catalog = RuleCatalog.load(catalog)
            self.assertEqual(
                loaded_catalog.lookup(
                    "CORE-000701",
                    standard_version="3.4",
                    rules_revision="v1.0.0-test",
                    rules_sha256=manifest.payload["rules_sha256"],
                )[0].standard_version,
                "3.4",
            )


if __name__ == "__main__":
    unittest.main()
