from __future__ import annotations

import unittest

from cdisc_rules_checker.manifest import probe_payload


class ManifestTests(unittest.TestCase):
    def test_probe_is_truthful_about_p1_capabilities(self) -> None:
        payload = probe_payload()
        self.assertEqual(payload["development_phase"], "P1-standalone-source")
        self.assertEqual(payload["engine_mode"], "fake")
        self.assertFalse(payload["validation_available"])
        self.assertEqual(payload["supported_formats"], ["xpt", "sas7bdat"])
        self.assertEqual(
            payload["supported_standard_versions"],
            ["3.2", "3.3", "3.4"],
        )


if __name__ == "__main__":
    unittest.main()
