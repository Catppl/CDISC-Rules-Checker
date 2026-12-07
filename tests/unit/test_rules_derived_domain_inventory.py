from __future__ import annotations

import json
import pickle
import tempfile
import unittest
from pathlib import Path

from scripts.build_rules_derived_domain_inventory import (
    build_expected_domain_inventory,
)


class RulesDerivedDomainInventoryTests(unittest.TestCase):
    def test_inventory_comes_from_rules_metadata_and_concrete_rule_targets(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache = root / "cache"
            cache.mkdir()
            (cache / "variables_metadata.pkl").write_bytes(
                pickle.dumps(
                    {
                        "library_variables_metadata/sdtmig/3-4": {
                            "AE": {},
                            "DS": {},
                        }
                    }
                )
            )
            classification = root / "classification.json"
            classification.write_text(
                json.dumps(
                    {
                        "rules_revision": "r1",
                        "entries": [
                            {
                                "sdtmig_version": "3.4",
                                "target_domains": ["SUPPDM"],
                            },
                            {
                                "sdtmig_version": "3.4",
                                "target_domains": ["ALL"],
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            output = root / "inventory.json"
            build_expected_domain_inventory(
                cache_path=cache,
                classification_path=classification,
                rules_revision="r1",
                output_path=output,
            )
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["inventory_role"], "expected-domain-universe")
            self.assertEqual(
                payload["domain_inventory"]["3.4"], ["AE", "DS", "SUPPDM"]
            )


if __name__ == "__main__":
    unittest.main()
