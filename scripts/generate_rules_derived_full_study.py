"""Build a rules-derived full-study universe and manifest in staging.

This chain is intentionally independent from the Excel dependency mapping,
resolver audit and post-run CORE index.  It describes a conservative domain
superset from the pinned rules classification plus explicit fixture recipes.
Actual fixture generation and CORE execution are later stages.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cdisc_rules_checker.rules_snapshot import sha256_file, write_json


def _relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def _text(value: object) -> str:
    return "" if value is None else str(value).strip()


def _assert_staging(output_dir: Path) -> None:
    resolved = output_dir.resolve()
    resources = (ROOT / "resources").resolve()
    if resolved == resources or resources in resolved.parents:
        raise ValueError(
            f"Full-study output must not write active resources: {resolved}"
        )


def _load_recipes(path: Path) -> tuple[list[dict[str, Any]], str]:
    files = [path] if path.is_file() else sorted(path.glob("*.json"))
    if not files:
        raise ValueError(f"No fixture recipe JSON found: {path}")
    recipes: list[dict[str, Any]] = []
    for file_path in files:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        raw = payload.get("recipes") if isinstance(payload, dict) else payload
        if not isinstance(raw, list) or not all(isinstance(item, dict) for item in raw):
            raise ValueError(
                f"Fixture recipe must contain an object array: {file_path}"
            )
        recipes.extend(raw)
    if not recipes:
        raise ValueError(f"Fixture recipe is empty: {path}")
    return recipes, _hash_recipe_files(files)


def _load_expected_inventory(
    path: Path | None,
) -> tuple[dict[str, set[str]], str | None]:
    if path is None:
        return {}, None
    resolved = path.resolve()
    payload = json.loads(resolved.read_text(encoding="utf-8"))
    if payload.get("inventory_role") != "expected-domain-universe":
        raise ValueError(
            "Expected domain inventory must be an independently generated "
            "expected-domain-universe artifact."
        )
    raw = payload.get("domain_inventory") or {}
    if not isinstance(raw, dict):
        raise TypeError("Expected domain inventory must be keyed by SDTMIG version.")
    inventory = {
        str(version): {
            _text(domain).upper() for domain in domains if _text(domain)
        }
        for version, domains in raw.items()
        if isinstance(domains, list)
    }
    return inventory, sha256_file(resolved)


def _hash_recipe_files(files: list[Path]) -> str:
    # Hash both relative names and file content so two recipe directories with
    # the same bytes in different files cannot be silently confused.
    import hashlib

    digest = hashlib.sha256()
    for file_path in files:
        digest.update(file_path.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(file_path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _load_rule_specific_scenarios(
    path: Path | None, revision: str
) -> list[dict[str, Any]]:
    if path is None:
        return []
    payload = json.loads(path.resolve().read_text(encoding="utf-8"))
    if str(payload.get("rules_revision") or "").strip() != revision:
        raise ValueError("Rule-specific fixture manifest revision does not match rules revision.")
    scenarios = payload.get("scenarios") or []
    if not isinstance(scenarios, list) or not all(isinstance(item, dict) for item in scenarios):
        raise TypeError("Rule-specific fixture manifest scenarios must be an object array.")
    return scenarios


def _matches(recipe: dict[str, Any], version: str, target: str) -> bool:
    recipe_version = _text(recipe.get("sdtmig_version") or recipe.get("version"))
    recipe_target = _text(
        recipe.get("target_domain_pattern") or recipe.get("target_domain")
    ).upper()
    return recipe_version in {"", "*", version} and recipe_target in {
        "",
        "*",
        target.upper(),
    }


def _select_recipe(
    recipes: list[dict[str, Any]], version: str, target: str
) -> dict[str, Any] | None:
    matches = [recipe for recipe in recipes if _matches(recipe, version, target)]
    if not matches:
        return None
    matches.sort(
        key=lambda item: (
            _text(item.get("recipe_id")),
            json.dumps(item, sort_keys=True),
        )
    )
    return matches[0]


def _recipe_inventory(recipes: list[dict[str, Any]]) -> dict[str, set[str]]:
    inventory: dict[str, set[str]] = {}
    for recipe in recipes:
        version = _text(recipe.get("sdtmig_version") or recipe.get("version"))
        target = _text(
            recipe.get("target_domain_pattern") or recipe.get("target_domain")
        ).upper()
        if not version or not target or target in {"*", "ALL"} or target.endswith("--"):
            continue
        inventory.setdefault(version, set()).add(target)
    return inventory


def _target_patterns_from_inventory(
    entry: dict[str, Any], version: str, inventory: dict[str, set[str]]
) -> list[str]:
    values = entry.get("target_domains") or []
    if isinstance(values, str):
        values = [values]
    raw = [_text(value).upper() for value in values if _text(value)]
    exclusions = [
        _text(value).upper()
        for value in entry.get("domain_exclusions", [])
        if _text(value)
    ]
    if not raw and not exclusions:
        raw = [
            value.strip().upper()
            for value in _text(entry.get("target_domain_pattern")).split(",")
            if value.strip()
        ]
    expanded: list[str] = []
    unresolved = False
    if not raw and exclusions:
        expanded.extend(
            sorted(
                domain
                for domain in inventory.get(version, set())
                if not any(_matches_pattern(domain, pattern) for pattern in exclusions)
            )
        )
    for value in raw:
        if value == "ALL":
            expanded.extend(sorted(inventory.get(version, set())))
        elif value.endswith("--"):
            prefix = value[:-2]
            expanded.extend(
                sorted(
                    domain
                    for domain in inventory.get(version, set())
                    if domain.startswith(prefix)
                )
            )
        elif len(value) in {2, 4, 6}:
            expanded.append(value)
        else:
            unresolved = True
    if unresolved or not expanded:
        expanded.append("<UNRESOLVED>")
    return list(dict.fromkeys(expanded))


def _matches_pattern(domain: str, pattern: str) -> bool:
    pattern = pattern.upper()
    return domain == pattern or (
        pattern.endswith("--") and domain.startswith(pattern[:-2])
    )


def build_full_study_artifacts(
    *,
    snapshot_path: Path,
    classification_path: Path,
    fixture_recipes: Path,
    output_dir: Path,
    rule_specific_manifest_path: Path | None = None,
    expected_domain_inventory_path: Path | None = None,
) -> dict[str, Any]:
    """Build deterministic universe and manifest without reading Excel data."""

    _assert_staging(output_dir)
    snapshot_path = snapshot_path.resolve()
    classification_path = classification_path.resolve()
    output_dir = output_dir.resolve()
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    classification = json.loads(classification_path.read_text(encoding="utf-8"))
    revision = _text(snapshot.get("rules_revision"))
    if revision != _text(classification.get("rules_revision")):
        raise ValueError("Rules snapshot and classification revisions do not match.")
    if not revision:
        raise ValueError("Rules snapshot is missing rules_revision.")
    recipes, recipes_sha256 = _load_recipes(fixture_recipes.resolve())
    expected_inventory_path = (
        expected_domain_inventory_path.resolve()
        if expected_domain_inventory_path
        else None
    )
    expected_inventory, expected_inventory_sha256 = _load_expected_inventory(
        expected_inventory_path
    )
    rule_specific_path = (
        rule_specific_manifest_path.resolve()
        if rule_specific_manifest_path
        else None
    )
    rule_specific_scenarios = _load_rule_specific_scenarios(rule_specific_path, revision)

    available_fixture_inventory = _recipe_inventory(recipes)
    entries: list[dict[str, Any]] = []
    for classification_entry in classification.get("entries", []):
        if not classification_entry.get("comparison_eligible"):
            continue
        version = _text(classification_entry.get("sdtmig_version"))
        core_id = _text(classification_entry.get("core_id"))
        related_from_rules = {
            _text(domain).upper()
            for domain in classification_entry.get("related_domains", [])
            if _text(domain)
        }
        for target in _target_patterns_from_inventory(
            classification_entry, version, expected_inventory
        ):
            recipe = _select_recipe(recipes, version, target)
            recipe_domains = set()
            recipe_id = None
            fixture_type = "generic"
            fixture_path = None
            if recipe:
                recipe_id = _text(recipe.get("recipe_id")) or None
                fixture_type = _text(recipe.get("fixture_type")) or "generic"
                fixture_path = _text(recipe.get("fixture_path")) or None
                values = recipe.get("candidate_domains") or recipe.get("domains") or []
                if isinstance(values, str):
                    values = [values]
                recipe_domains = {
                    _text(value).upper() for value in values if _text(value)
                }
            candidate_domains = sorted({target, *related_from_rules, *recipe_domains})
            if recipe is None:
                status = "BLOCKED"
                reason = "No explicit fixture recipe matches this version/target."
            elif not fixture_path:
                status = "UNEXECUTED"
                reason = "Recipe declares the domain superset but no generated fixture path yet."
            else:
                status = "DECLARED"
                reason = (
                    "Fixture path is declared; read-back and CORE validation are "
                    "reported separately as post-run validation state."
                )
            entries.append(
                {
                    "rules_revision": revision,
                    "sdtmig_version": version,
                    "target_domain": target,
                    "target_domain_pattern": classification_entry.get(
                        "target_domain_pattern"
                    ),
                    "domain_exclusions": sorted(
                        {
                            _text(value).upper()
                            for value in classification_entry.get(
                                "domain_exclusions", []
                            )
                            if _text(value)
                        }
                    ),
                    "scenario_id": f"F-{version}-{target}",
                    "core_id": core_id,
                    "classification": classification_entry.get("classification"),
                    "rule_hash": classification_entry.get("rule_hash"),
                    "related_domains_from_rules": sorted(related_from_rules),
                    "candidate_domains": candidate_domains,
                    "recipe_id": recipe_id,
                    "fixture_type": fixture_type,
                    "fixture_path": fixture_path,
                    "status": status,
                    "reason": reason,
                }
            )
    classification_by_key = {
        (
            _text(entry.get("sdtmig_version")),
            _text(entry.get("core_id")),
        ): entry
        for entry in classification.get("entries", [])
    }
    specific_keys = {
        (
            _text(scenario.get("sdtmig_version")),
            _text(scenario.get("core_id")),
        )
        for scenario in rule_specific_scenarios
    }
    if specific_keys:
        entries = [
            entry
            for entry in entries
            if not (
                (entry["sdtmig_version"], entry["core_id"]) in specific_keys
                and entry["target_domain"] == "<UNRESOLVED>"
            )
        ]
    for scenario in rule_specific_scenarios:
        version = _text(scenario.get("sdtmig_version"))
        core_id = _text(scenario.get("core_id"))
        target = _text(scenario.get("target_domain")).upper()
        fixture_path = _text(scenario.get("fixture_path")) or None
        if not version or not core_id or not target:
            raise ValueError(f"Incomplete rule-specific scenario: {scenario}")
        classification_entry = classification_by_key.get((version, core_id))
        if classification_entry is None:
            raise ValueError(
                f"Rule-specific scenario is not present in classification: {version}/{core_id}"
            )
        expected_context = {
            _text(value).upper()
            for value in scenario.get("expected_context_domains", [])
            if _text(value)
        }
        related_from_rules = {
            _text(domain).upper()
            for domain in classification_entry.get("related_domains", [])
            if _text(domain)
        }
        candidate_values = scenario.get("candidate_domains") or [target, *expected_context]
        if isinstance(candidate_values, str):
            candidate_values = [candidate_values]
        candidate_domains = sorted(
            {
                target,
                *related_from_rules,
                *(_text(value).upper() for value in candidate_values if _text(value)),
            }
        )
        entries.append(
            {
                "rules_revision": revision,
                "sdtmig_version": version,
                "target_domain": target,
                "target_domain_pattern": scenario.get(
                    "target_domain_pattern", classification_entry.get("target_domain_pattern")
                ),
                "domain_exclusions": sorted(
                    {
                        _text(value).upper()
                        for value in classification_entry.get("domain_exclusions", [])
                        if _text(value)
                    }
                ),
                "scenario_id": f"F-{version}-{target}",
                "core_id": core_id,
                "classification": classification_entry.get("classification"),
                "rule_hash": classification_entry.get("rule_hash"),
                "related_domains_from_rules": sorted(related_from_rules),
                "candidate_domains": candidate_domains,
                "recipe_id": _text(scenario.get("scenario_id")) or None,
                "fixture_type": "rule-specific",
                "fixture_path": fixture_path,
                "status": "DECLARED" if fixture_path else "UNEXECUTED",
                "reason": (
                    "Rule-specific fixture path is declared; read-back and CORE "
                    "validation are reported separately as post-run validation state."
                    if fixture_path
                    else "Rule-specific scenario has no fixture path."
                ),
                "rule_specific_manifest": _relative(rule_specific_path) if rule_specific_path else None,
            }
        )
    entries.sort(
        key=lambda item: (
            item["sdtmig_version"],
            item["target_domain"],
            item["core_id"],
        )
    )
    provenance = {
        "rules_revision": revision,
        "source_pipeline": "rules-derived-full-study",
        "rules_snapshot": _relative(snapshot_path),
        "rules_snapshot_sha256": sha256_file(snapshot_path),
        "classification": _relative(classification_path),
        "classification_sha256": sha256_file(classification_path),
        "rules_cache_sha256": (snapshot.get("source") or {}).get("cache_sha256", ""),
        "fixture_recipes": _relative(fixture_recipes.resolve()),
        "fixture_recipes_sha256": recipes_sha256,
        "expected_domain_inventory_path": (
            _relative(expected_inventory_path) if expected_inventory_path else None
        ),
        "expected_domain_inventory_sha256": expected_inventory_sha256,
        "expected_domain_inventory_role": (
            "rules-cache-derived" if expected_inventory_path else None
        ),
        "available_fixture_inventory": {
            version: sorted(domains)
            for version, domains in sorted(available_fixture_inventory.items())
        },
        "available_fixture_inventory_role": "fixture-recipes-only",
        "rule_specific_manifest": (
            _relative(rule_specific_path) if rule_specific_path else None
        ),
        "rule_specific_manifest_sha256": (
            sha256_file(rule_specific_path) if rule_specific_path else None
        ),
        "expected_domain_inventory": {
            version: sorted(domains)
            for version, domains in sorted(expected_inventory.items())
        },
    }
    universe = {
        "schema_version": 1,
        **provenance,
        "derivation": "classification comparison-eligible entries + explicit conservative fixture recipe superset",
        "entries": entries,
    }
    manifest_entries = [
        {
            **entry,
            "input_scope": "full-study",
            "fixture_files": ([entry["fixture_path"]] if entry["fixture_path"] else []),
        }
        for entry in entries
    ]
    manifest = {
        "schema_version": 1,
        **provenance,
        "source_universe_sha256": "",
        "entries": manifest_entries,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    universe_path = output_dir / "rules-derived-full-study-universe.json"
    manifest_path = output_dir / "full-study-manifest.json"
    write_json(universe_path, universe)
    manifest["source_universe_sha256"] = sha256_file(universe_path)
    write_json(manifest_path, manifest)
    return {
        "rules_revision": revision,
        "source_pipeline": "rules-derived-full-study",
        "universe": _relative(universe_path),
        "manifest": _relative(manifest_path),
        "entry_count": len(entries),
        "status_counts": {
            status: sum(entry["status"] == status for entry in entries)
            for status in sorted({entry["status"] for entry in entries})
        },
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build a rules-derived full-study universe and manifest in staging."
    )
    parser.add_argument("--rules-snapshot", type=Path, required=True)
    parser.add_argument("--classification", type=Path, required=True)
    parser.add_argument("--fixture-recipes", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--rule-specific-manifest", type=Path)
    parser.add_argument(
        "--expected-domain-inventory",
        type=Path,
        help="Rules-cache-derived expected domain universe; never inferred from fixture recipes.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    result = build_full_study_artifacts(
        snapshot_path=arguments.rules_snapshot,
        classification_path=arguments.classification,
        fixture_recipes=arguments.fixture_recipes,
        output_dir=arguments.output_dir,
        rule_specific_manifest_path=arguments.rule_specific_manifest,
        expected_domain_inventory_path=arguments.expected_domain_inventory,
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
