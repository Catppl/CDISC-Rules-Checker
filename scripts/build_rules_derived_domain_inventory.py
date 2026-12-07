"""Build an expected SDTM domain universe from pinned rules metadata.

This inventory is deliberately separate from fixture recipes.  The rules
cache supplies standard domains, while concrete target domains explicitly
declared by the rules classification (for example ``SUPPDM``) are added as
rule-derived special domains.  Fixture recipes remain an available-physical-
fixture inventory only; they cannot silently define the expected universe.
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cdisc_rules_checker.rules_snapshot import sha256_file, sha256_tree, write_json


def _relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def _text(value: object) -> str:
    return "" if value is None else str(value).strip()


def _cache_sha256(cache_path: Path) -> str:
    return sha256_file(cache_path) if cache_path.is_file() else sha256_tree(cache_path)


def _metadata_path(cache_path: Path) -> Path:
    path = cache_path / "variables_metadata.pkl" if cache_path.is_dir() else cache_path
    if not path.is_file():
        raise FileNotFoundError(f"variables_metadata.pkl was not found: {path}")
    return path


def _version_key(version: str) -> str:
    return f"library_variables_metadata/sdtmig/{version.replace('.', '-')}"


def build_expected_domain_inventory(
    *, cache_path: Path, classification_path: Path, rules_revision: str, output_path: Path
) -> dict[str, Any]:
    cache_path = cache_path.resolve()
    classification_path = classification_path.resolve()
    output_path = output_path.resolve()
    classification = json.loads(classification_path.read_text(encoding="utf-8"))
    if _text(classification.get("rules_revision")) != rules_revision:
        raise ValueError("Classification and rules revision do not match.")
    metadata = pickle.loads(_metadata_path(cache_path).read_bytes())
    if not isinstance(metadata, dict):
        raise TypeError("variables_metadata.pkl must contain an object.")

    versions = sorted(
        {
            _text(entry.get("sdtmig_version"))
            for entry in classification.get("entries", [])
            if _text(entry.get("sdtmig_version"))
        }
    )
    inventory: dict[str, set[str]] = {}
    for version in versions:
        key = _version_key(version)
        domains = metadata.get(key)
        if not isinstance(domains, dict):
            raise TypeError(f"Rules cache has no SDTM domain metadata for {version}.")
        inventory[version] = {_text(domain).upper() for domain in domains if _text(domain)}

    # Add concrete target domains explicitly present in the pinned rule
    # classification.  Pattern values remain patterns and are not expanded
    # from fixture files.
    for entry in classification.get("entries", []):
        version = _text(entry.get("sdtmig_version"))
        if not version:
            continue
        values = entry.get("target_domains") or []
        if isinstance(values, str):
            values = [values]
        for value in values:
            domain = _text(value).upper()
            if domain and domain != "ALL" and not domain.endswith("--"):
                inventory.setdefault(version, set()).add(domain)

    payload = {
        "schema_version": 1,
        "rules_revision": rules_revision,
        "source_pipeline": "rules-cache-domain-inventory",
        "inventory_role": "expected-domain-universe",
        "cache_path": _relative(cache_path),
        "cache_sha256": _cache_sha256(cache_path),
        "variables_metadata_path": _relative(_metadata_path(cache_path)),
        "variables_metadata_sha256": sha256_file(_metadata_path(cache_path)),
        "classification": _relative(classification_path),
        "classification_sha256": sha256_file(classification_path),
        "domain_inventory": {
            version: sorted(domains) for version, domains in sorted(inventory.items())
        },
        "provenance_note": (
            "Expected domains come from pinned CORE SDTM metadata plus concrete "
            "targets declared by rules classification; fixture recipes are not "
            "used to define this inventory."
        ),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(output_path, payload)
    return {
        "output": _relative(output_path),
        "rules_revision": rules_revision,
        "versions": sorted(payload["domain_inventory"]),
        "domain_counts": {
            version: len(domains)
            for version, domains in payload["domain_inventory"].items()
        },
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-path", type=Path, required=True)
    parser.add_argument("--classification", type=Path, required=True)
    parser.add_argument("--rules-revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    print(
        json.dumps(
            build_expected_domain_inventory(
                cache_path=args.cache_path,
                classification_path=args.classification,
                rules_revision=args.rules_revision,
                output_path=args.output,
            ),
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
