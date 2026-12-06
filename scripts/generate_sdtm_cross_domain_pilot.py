"""Generate the small, fixed-data dependency-selection pilot corpus.

The expected context domains in this file are reviewed inputs copied from the
cross-domain workbook.  They are intentionally not obtained from the
application resolver.  The pilot compares target-only, mapped-context, and
full-study scopes while keeping each study's bytes unchanged.

This is a test-only script.  It requires pandas and pyreadstat in the Python
environment used for the pilot; it does not add either package to the product.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "tests/fixtures/sdtm_cross_domain/pilot"
RULES_REVISION = (ROOT / "vendor/RULES_REVISION.txt").read_text().strip()
XPT_TIMESTAMP = b"01JAN26:00:00:00"
XPT_TIMESTAMP_PATTERN = re.compile(rb"\d{2}[A-Z]{3}\d{2}:\d{2}:\d{2}:\d{2}")


def _rows(domain: str, fields: dict[str, list[Any]]) -> dict[str, Any]:
    lengths = {len(values) for values in fields.values()}
    if len(lengths) != 1:
        raise ValueError(f"Unequal row lengths for {domain}: {lengths}")
    return {"domain": domain, "fields": fields}


AE = _rows(
    "AE",
    {
        "STUDYID": ["PILOT"],
        "USUBJID": ["SUBJ-01"],
        "DOMAIN": ["AE"],
        "AESEQ": [1],
        "AETERM": ["HEADACHE"],
        "AEOUT": ["RECOVERED"],
    },
)

LB = _rows(
    "LB",
    {
        "STUDYID": ["PILOT"],
        "USUBJID": ["SUBJ-01"],
        "DOMAIN": ["LB"],
        "LBSEQ": [1],
        "LBTESTCD": ["ALT"],
    },
)


SCENARIOS: tuple[dict[str, Any], ...] = (
    {
        "scenario_id": "P01-3.2-DS-DM",
        "sdtmig_version": "3.2",
        "target_domain": "DS",
        "related_domains": ["DM"],
        "relationship_type": "Match Datasets",
        "evidence_refs": [{"sheet": "规则证据", "row": 9, "core_ids": ["CORE-000034"]}],
        "unrelated_domains": ["LB"],
        "datasets": {
            "DS": _rows(
                "DS",
                {
                    "STUDYID": ["PILOT"],
                    "USUBJID": ["SUBJ-01"],
                    "DOMAIN": ["DS"],
                    "DSSEQ": [1],
                    "DSDECOD": ["DEATH"],
                    "DSSTDTC": ["2020-01-01"],
                },
            ),
            "DM": _rows(
                "DM",
                {
                    "STUDYID": ["PILOT"],
                    "USUBJID": ["SUBJ-01"],
                    "DOMAIN": ["DM"],
                    "DTHDTC": ["2020-01-02"],
                },
            ),
            "LB": LB,
        },
        "expected_context_domains": ["DM"],
        "expected_observation": {
            "core_ids": ["CORE-000034"],
            "target_domain": "DS",
            "usubjid": "SUBJ-01",
        },
    },
    {
        "scenario_id": "P02-3.2-SV-SE",
        "sdtmig_version": "3.2",
        "target_domain": "SV",
        "related_domains": ["SE"],
        "relationship_type": "Match Datasets + cross-domain conditional variable",
        "evidence_refs": [
            {"sheet": "规则证据", "row": 12, "core_ids": ["CORE-000097"]},
            {"sheet": "规则证据", "row": 13, "core_ids": ["CORE-000097"]},
        ],
        "unrelated_domains": ["LB"],
        "datasets": {
            "SV": _rows(
                "SV",
                {
                    "STUDYID": ["PILOT"],
                    "USUBJID": ["SUBJ-01"],
                    "DOMAIN": ["SV"],
                    "VISITNUM": [1],
                    "EPOCH": ["SCREENING"],
                    "SVSTDTC": ["2020-01-15"],
                },
            ),
            "SE": _rows(
                "SE",
                {
                    "STUDYID": ["PILOT"],
                    "USUBJID": ["SUBJ-01"],
                    "DOMAIN": ["SE"],
                    "EPOCH": ["SCREENING"],
                    "SESTDTC": ["2020-01-15"],
                    "SEENDTC": ["2020-01-15"],
                },
            ),
            "LB": LB,
        },
        "expected_context_domains": ["SE"],
        "expected_observation": {
            "core_ids": ["CORE-000097"],
            "target_domain": "SV",
            "usubjid": "SUBJ-01",
        },
    },
    {
        "scenario_id": "P03-3.2-SUPPAE-RDOMAIN",
        "sdtmig_version": "3.2",
        "target_domain": "SUPPAE",
        "related_domains": ["AE"],
        "relationship_type": "SUPP-- + dynamic RDOMAIN",
        "evidence_refs": [
            {"sheet": "规则证据", "row": 83, "core_ids": ["CORE-000712"]}
        ],
        "unrelated_domains": ["LB"],
        "datasets": {
            "SUPPAE": _rows(
                "SUPPAE",
                {
                    "STUDYID": ["PILOT"],
                    "USUBJID": ["SUBJ-01"],
                    "RDOMAIN": ["AE"],
                    "IDVAR": ["AESEQ"],
                    "IDVARVAL": ["1"],
                    "QNAM": ["QSEV"],
                    "QVAL": ["MILD"],
                },
            ),
            "AE": AE,
            "LB": LB,
        },
        "expected_context_domains": ["AE"],
        "expected_observation": {
            "core_ids": ["CORE-000712"],
            "target_domain": "SUPPAE",
            "usubjid": "SUBJ-01",
        },
        "dynamic_field": "RDOMAIN",
    },
    {
        "scenario_id": "P04-3.2-RELREC-RDOMAIN",
        "sdtmig_version": "3.2",
        "target_domain": "RELREC",
        "related_domains": ["AE"],
        "relationship_type": "RELREC + dynamic RDOMAIN",
        "evidence_refs": [
            {"sheet": "规则证据", "row": 99, "core_ids": ["CORE-000916"]}
        ],
        "unrelated_domains": ["LB"],
        "datasets": {
            "RELREC": _rows(
                "RELREC",
                {
                    "STUDYID": ["PILOT"],
                    "USUBJID": ["SUBJ-01"],
                    "RDOMAIN": ["AE"],
                    "IDVAR": ["AESEQ"],
                    "IDVARVAL": ["1"],
                    "RELTYPE": ["ASSOCIATED WITH"],
                },
            ),
            "AE": AE,
            "LB": LB,
        },
        "expected_context_domains": ["AE"],
        "expected_observation": {
            "core_ids": ["CORE-000916"],
            "target_domain": "RELREC",
            "usubjid": "SUBJ-01",
        },
        "dynamic_field": "RDOMAIN",
    },
    {
        "scenario_id": "P05-3.2-CO-RDOMAIN",
        "sdtmig_version": "3.2",
        "target_domain": "CO",
        "related_domains": ["DM"],
        "relationship_type": "CO + dynamic RDOMAIN",
        "evidence_refs": [{"sheet": "规则证据", "row": 8, "core_ids": ["CORE-000017"]}],
        "unrelated_domains": ["LB"],
        "datasets": {
            "CO": _rows(
                "CO",
                {
                    "STUDYID": ["PILOT"],
                    "USUBJID": ["SUBJ-01"],
                    "RDOMAIN": ["DM"],
                    "IDVAR": [""],
                    "IDVARVAL": ["SUBJ-01"],
                    "COVAL": ["COMMENT"],
                },
            ),
            "DM": {
                "domain": "DM",
                "fields": {
                    "STUDYID": ["PILOT"],
                    "USUBJID": ["SUBJ-01"],
                    "DOMAIN": ["DM"],
                    "DTHDTC": ["2020-01-02"],
                },
            },
            "LB": LB,
        },
        "expected_context_domains": ["DM"],
        "expected_observation": {
            "core_ids": ["CORE-000017"],
            "target_domain": "CO",
            "usubjid": "SUBJ-01",
        },
        "dynamic_field": "RDOMAIN",
    },
    {
        "scenario_id": "P06-3.x-AE-RELREC-version-difference",
        "sdtmig_versions": ["3.2", "3.3", "3.4"],
        "target_domain": "AE",
        "related_domains": ["RELREC"],
        "relationship_type": "Version-specific general context",
        "evidence_refs": [{"sheet": "版本差异", "row": 7}],
        "unrelated_domains": ["LB"],
        "datasets": {
            "AE": AE,
            "RELREC": {
                "domain": "RELREC",
                "fields": {
                    "STUDYID": ["PILOT"],
                    "USUBJID": ["SUBJ-01"],
                    "RDOMAIN": ["AE"],
                    "IDVAR": ["AESEQ"],
                    "IDVARVAL": ["1"],
                    "RELTYPE": ["ASSOCIATED WITH"],
                },
            },
            "LB": LB,
        },
        "expected_context_domains_by_version": {
            "3.2": [],
            "3.3": [],
            "3.4": ["RELREC"],
        },
        "mapping_assertion": "The workbook row describes RELREC as a 3.4-added ALL/category association; actual candidate selection must be compared with the reviewed row and not inferred from the resolver.",
        "selection_only": True,
    },
    {
        "scenario_id": "P07-3.2-SV-TV",
        "sdtmig_version": "3.2",
        "target_domain": "SV",
        "related_domains": ["TV"],
        "relationship_type": "Operations.domain",
        "evidence_refs": [
            {"sheet": "规则证据", "row": 30, "core_ids": ["CORE-000204"]}
        ],
        "unrelated_domains": ["LB"],
        "datasets": {
            "SV": _rows(
                "SV",
                {
                    "STUDYID": ["PILOT"],
                    "USUBJID": ["SUBJ-01"],
                    "DOMAIN": ["SV"],
                    "VISITNUM": [1],
                    "SVSTDTC": ["2020-01-15"],
                },
            ),
            "TV": _rows(
                "TV",
                {
                    "STUDYID": ["PILOT"],
                    "DOMAIN": ["TV"],
                    "VISITNUM": [1],
                },
            ),
            "LB": LB,
        },
        "expected_context_domains": ["TV"],
        "expected_observation": {
            "core_ids": ["CORE-000204"],
            "target_domain": "SV",
            "usubjid": "SUBJ-01",
        },
    },
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_dataset(path: Path, spec: dict[str, Any]) -> dict[str, Any]:
    try:
        import pandas as pd
        import pyreadstat
    except ImportError as error:  # pragma: no cover - environment guard
        raise SystemExit(
            "Pilot generation requires pandas and pyreadstat in the selected Python."
        ) from error

    frame = pd.DataFrame(spec["fields"])
    pyreadstat.write_xport(
        frame,
        str(path),
        table_name=spec["domain"],
        file_format_version=5,
    )
    # pyreadstat writes the current creation timestamp twice in the XPT header.
    # Normalize that non-semantic metadata so regenerated pilot bytes remain
    # comparable; read-back below is the validity check after this rewrite.
    raw = path.read_bytes()
    normalized = XPT_TIMESTAMP_PATTERN.sub(XPT_TIMESTAMP, raw)
    path.write_bytes(normalized)
    read_frame, _metadata = pyreadstat.read_xport(str(path))
    expected_columns = list(spec["fields"])
    actual_columns = list(read_frame.columns)
    if actual_columns != expected_columns:
        raise ValueError(f"Read-back columns differ for {path.name}: {actual_columns}")
    if len(read_frame) != len(frame):
        raise ValueError(f"Read-back row count differs for {path.name}")
    for column, values in spec["fields"].items():
        actual = read_frame[column].tolist()
        for index, expected in enumerate(values):
            got = actual[index]
            if expected == "":
                if got not in ("", None):
                    raise ValueError(
                        f"Read-back missing value differs for {path.name}:{column}"
                    )
            elif isinstance(expected, (int, float)) and not isinstance(expected, bool):
                if float(got) != float(expected):
                    raise ValueError(
                        f"Read-back numeric value differs for {path.name}:{column}:{index}: {got!r} != {expected!r}"
                    )
            elif str(got) != str(expected):
                raise ValueError(
                    f"Read-back value differs for {path.name}:{column}:{index}: {got!r} != {expected!r}"
                )
    return {
        "domain": spec["domain"],
        "columns": actual_columns,
        "row_count": len(read_frame),
        "key_values": {
            column: read_frame[column].astype(str).tolist()
            for column in ("STUDYID", "USUBJID", "RDOMAIN", "IDVAR", "IDVARVAL")
            if column in read_frame.columns
        },
        "sha256": _sha256(path),
        "readback": "PASS",
    }


def build(output: Path) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=True)
    workbook = ROOT / "resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx"
    manifest: dict[str, Any] = {
        "schema_version": 1,
        "corpus": "single-domain-dependency-pilot",
        "status": "GENERATED_PENDING_CORE",
        "rules_revision": RULES_REVISION,
        "sources": {
            "workbook": {
                "path": str(workbook.relative_to(ROOT)),
                "sha256": _sha256(workbook),
            },
            "rules_cache": {
                "path": "vendor/core/resources/cache/rules.pkl",
                "sha256": _sha256(ROOT / "vendor/core/resources/cache/rules.pkl"),
            },
            "expected_source_policy": "reviewed workbook rows and fixed rules cache; never resolver output",
        },
        "scenarios": [],
    }
    for scenario in SCENARIOS:
        scenario_dir = output / scenario["scenario_id"]
        scenario_dir.mkdir(parents=True, exist_ok=True)
        file_records = []
        for domain, spec in scenario["datasets"].items():
            path = scenario_dir / f"{domain.lower()}.xpt"
            readback = _write_dataset(path, spec)
            file_records.append({"name": path.name, **readback})
        versions = scenario.get("sdtmig_versions") or [scenario["sdtmig_version"]]
        for version in versions:
            expected_context = scenario.get(
                "expected_context_domains_by_version", {}
            ).get(version, scenario.get("expected_context_domains", []))
            manifest["scenarios"].append(
                {
                    "scenario_id": scenario["scenario_id"],
                    "sdtmig_version": version,
                    "target_domain": scenario["target_domain"],
                    "related_domains": scenario["related_domains"],
                    "relationship_type": scenario["relationship_type"],
                    "evidence_refs": scenario["evidence_refs"],
                    "unrelated_domains": scenario["unrelated_domains"],
                    "files": file_records,
                    "expected_context_domains": expected_context,
                    "expected_selection_source": "reviewed workbook row, independently entered",
                    "expected_observation": scenario.get("expected_observation"),
                    "dynamic_field": scenario.get("dynamic_field"),
                    "selection_only": scenario.get("selection_only", False),
                    "scope_cases": [
                        {
                            "scope": "target-only",
                            "input_domains": [scenario["target_domain"]],
                            "classification_if_missing": "DEPENDENCY_UNAVAILABLE_NOT_PASS",
                            "actual": None,
                            "status": "PENDING",
                        },
                        {
                            "scope": "mapped-context",
                            "input_domains": [
                                scenario["target_domain"],
                                *expected_context,
                            ],
                            "classification_if_missing": None,
                            "actual": None,
                            "status": "PENDING",
                        },
                        {
                            "scope": "full-study",
                            "input_domains": [
                                record["domain"] for record in file_records
                            ],
                            "classification_if_missing": None,
                            "actual": None,
                            "status": "PENDING",
                        },
                    ],
                    "comparison_status": "PENDING",
                    "reason": None,
                }
            )
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    manifest = build(args.output.resolve())
    print(
        json.dumps(
            {
                "output": str(args.output.resolve()),
                "scenarios": len(manifest["scenarios"]),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
