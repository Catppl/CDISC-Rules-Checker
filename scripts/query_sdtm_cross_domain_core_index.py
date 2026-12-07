"""Print a compact, human-readable view of one CORE ID logical index entry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INDEX = ROOT / "tests/fixtures/sdtm_cross_domain/global/core-index.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_id")
    parser.add_argument("--index", type=Path, default=DEFAULT_INDEX)
    args = parser.parse_args()
    index = json.loads(args.index.resolve().read_text(encoding="utf-8"))
    record = index.get("core_ids", {}).get(args.core_id)
    if record is None:
        raise SystemExit(f"CORE ID not found: {args.core_id}")
    entries = record.get("entries", [])
    print(args.core_id)
    print(f"Rules revision: {record.get('rules_revision')}")
    print("Versions:")
    for version in sorted({entry["sdtmig_version"] for entry in entries}):
        print(f"- {version}")
    print("Targets:")
    for target in sorted({entry["target_domain"] for entry in entries}):
        print(f"- {target}")
    print("Scenarios:")
    for scenario in sorted(
        {entry["scenario_id"] for entry in entries if entry.get("scenario_id")}
    ):
        print(f"- {scenario}")
    print("Evidence:")
    for entry in entries:
        source = entry["evidence_source"]
        validation = entry.get("validation", {})
        print(
            f"- {entry['sdtmig_version']} {entry['target_domain']} "
            f"{entry['scenario_id']} {source['sheet']} row {source['row']} "
            f"related={entry.get('related_domain')} "
            f"fixture={entry.get('fixture_type')} "
            f"status={validation.get('comparison_status')}"
        )


if __name__ == "__main__":
    main()
