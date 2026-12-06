"""Audit all generated global fixtures against the real dependency resolver.

Expected context is loaded from the global manifest generated from the Excel
workbook.  Resolver output is recorded only as actual evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from cdisc_rules_checker.domain_validation import (
    DependencyCatalog,
    dataset_domain,
    relationship_reader,
    resolve_preview,
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit(manifest_path: Path, relationship_python: Path) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = manifest_path.parent
    catalog = DependencyCatalog.load()
    if catalog.revision != manifest["rules_revision"]:
        raise RuntimeError("manifest and bundled dependency catalog revisions differ")
    reader = relationship_reader(relationship_python)
    results: list[dict[str, Any]] = []
    for scenario in manifest["scenarios"]:
        scenario_dir = root / scenario["scenario_id"]
        files = sorted(scenario_dir.glob("*.xpt"))
        available = sorted(
            {dataset_domain(path.name) for path in files if dataset_domain(path.name)}
        )
        preview = resolve_preview(
            scenario_dir,
            scenario["sdtmig_version"],
            scenario["target_domain"],
            catalog,
            catalog.revision,
            reader,
        )
        actual = sorted(
            domain
            for domain in preview.related
            if domain != scenario["target_domain"] and domain in available
        )
        expected = sorted(set(scenario["expected_context_domains"]) & set(available))
        unrelated = set(scenario["unrelated_domains"])
        unexpected_unrelated = sorted(unrelated & set(actual))
        status = "PASS" if actual == expected and not unexpected_unrelated else "FAIL"
        results.append(
            {
                "scenario_id": scenario["scenario_id"],
                "sdtmig_version": scenario["sdtmig_version"],
                "target_domain": scenario["target_domain"],
                "target_domain_pattern": scenario["target_domain_pattern"],
                "expected_context_domains": expected,
                "actual_resolver_context_domains": actual,
                "available_domains": available,
                "unrelated_domains": sorted(unrelated),
                "unexpected_unrelated_domains": unexpected_unrelated,
                "resolver_warnings": list(preview.warnings),
                "input_files": [path.name for path in files],
                "input_sha256": {path.name: sha256(path) for path in files},
                "status": status,
            }
        )
    return {
        "manifest": str(manifest_path),
        "rules_revision": manifest["rules_revision"],
        "source_workbook_sha256": manifest["source_workbook_sha256"],
        "results": results,
        "summary": {
            "scenario_entries": len(results),
            "pass": sum(item["status"] == "PASS" for item in results),
            "fail": sum(item["status"] == "FAIL" for item in results),
            "unrelated_exclusion_pass": sum(
                not item["unexpected_unrelated_domains"] for item in results
            ),
            "formats": {"XPT": sum(len(item["input_files"]) for item in results)},
            "sas7bdat": "BLOCKED: no legal writer or reviewed fixture",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--relationship-python", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.manifest.resolve(), args.relationship_python.absolute())
    args.output.resolve().write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(result["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
