"""Generate the minimal rule-specific AP-- fixture for CORE-000235.

This fixture is intentionally separate from the generic global corpus.  It
keeps the APDM/DM/POOLDEF relationship fixed and uses scope selection as the
test variable.  The writer reopens every XPT and records the read-back checks
before the fixture is eligible for a CORE run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import pandas as pd
import pyreadstat

ROOT = Path(__file__).resolve().parents[1]
XPT_TIMESTAMP = b"01JAN26:00:00:00"
XPT_TIMESTAMP_PATTERN = re.compile(rb"\d{2}[A-Z]{3}\d{2}:\d{2}:\d{2}:\d{2}")
VERSIONS = ("3.2", "3.3", "3.4")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def _write_xpt(path: Path, domain: str, fields: dict[str, list[Any]]) -> dict[str, Any]:
    frame = pd.DataFrame(fields)
    path.parent.mkdir(parents=True, exist_ok=True)
    pyreadstat.write_xport(
        frame,
        str(path),
        table_name=domain[:8],
        file_format_version=5,
    )
    path.write_bytes(XPT_TIMESTAMP_PATTERN.sub(XPT_TIMESTAMP, path.read_bytes()))
    data, metadata = pyreadstat.read_xport(str(path), output_format="dict")
    columns = list(metadata.column_names)
    row_count = len(next(iter(data.values()), []))
    if columns != list(frame.columns) or row_count != len(frame):
        raise RuntimeError(
            f"XPT read-back mismatch for {path}: "
            f"columns={columns!r}, rows={row_count}, expected={list(frame.columns)!r}/{len(frame)}"
        )
    return {
        "dataset_domain": domain,
        "columns": columns,
        "row_count": row_count,
        "key_values": {
            key: data[key][0]
            for key in ("STUDYID", "USUBJID", "DOMAIN", "RSUBJID", "POOLID")
            if key in data
        },
        "missing_values": {
            key: sum(value is None for value in data[key]) for key in columns
        },
        "sha256": _sha256(path),
        "readback_status": "PASS",
    }


def generate(output_dir: Path) -> dict[str, Any]:
    output_dir = output_dir.resolve()
    scenarios: list[dict[str, Any]] = []
    for version in VERSIONS:
        scenario_dir = output_dir / f"G-{version}-APDM"
        files = {
            "APDM": _write_xpt(
                scenario_dir / "apdm.xpt",
                "APDM",
                {
                    "STUDYID": ["AP-TEST"],
                    "USUBJID": ["P001"],
                    "DOMAIN": ["APDM"],
                    # The related subject exists only when DM is loaded.  This
                    # keeps target-only/missing-context behavior observable
                    # without mutating the fixture between scopes.
                    "RSUBJID": ["P001"],
                    "SEQ": [1],
                },
            ),
            "DM": _write_xpt(
                scenario_dir / "dm.xpt",
                "DM",
                {
                    "STUDYID": ["AP-TEST"],
                    "USUBJID": ["P001"],
                    "DOMAIN": ["DM"],
                    "SEQ": [1],
                },
            ),
            "POOLDEF": _write_xpt(
                scenario_dir / "pooldef.xpt",
                "POOLDEF",
                {
                    "STUDYID": ["AP-TEST"],
                    "POOLID": ["POOL1"],
                    "DOMAIN": ["POOLDEF"],
                },
            ),
            "LB": _write_xpt(
                scenario_dir / "lb.xpt",
                "LB",
                {
                    "STUDYID": ["AP-TEST"],
                    "USUBJID": ["P001"],
                    "DOMAIN": ["LB"],
                    "SEQ": [1],
                },
            ),
        }
        scenarios.append(
            {
                "scenario_id": f"R-CORE-000235-{version}-APDM",
                "sdtmig_version": version,
                "target_domain_pattern": "AP--",
                "target_domain": "APDM",
                "core_id": "CORE-000235",
                "fixture_type": "rule-specific",
                "fixture_path": _relative(scenario_dir),
                "candidate_domains": sorted(files),
                "expected_context_domains": ["DM", "POOLDEF"],
                "unrelated_domains": ["LB"],
                "readback": files,
            }
        )
    manifest = {
        "schema_version": 1,
        "rules_revision": (ROOT / "vendor/RULES_REVISION.txt").read_text().strip(),
        "source_pipeline": "rule-specific-fixture-generator",
        "core_id": "CORE-000235",
        "target_domain_pattern": "AP--",
        "scenarios": scenarios,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return {
        "output": str(output_dir),
        "manifest": str(manifest_path),
        "scenario_count": len(scenarios),
        "readback_failures": sum(
            item["readback_status"] != "PASS"
            for scenario in scenarios
            for item in scenario["readback"].values()
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "tests/fixtures/sdtm_cross_domain/rules/CORE-000235",
    )
    args = parser.parse_args()
    print(json.dumps(generate(args.output_dir), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
