"""Deterministic rules snapshot and classification helpers.

This module deliberately contains no CORE execution or application resolver
logic.  It turns a pinned ``list-rules`` payload into traceable metadata used
by the rules-update staging pipeline.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

SNAPSHOT_SCHEMA_VERSION = 1
CLASSIFICATION_SCHEMA_VERSION = 2
DYNAMIC_MARKERS = (
    "RDOMAIN",
    "RELREC",
    "SUPP--",
    "STUDY_DOMAINS",
    "STUDY DOMAIN",
    "DOMAIN_INVENTORY",
)

# ``get_dataset`` is also used by CORE rules to inspect variables.  Only
# retain a condition target as a study-context domain when the rule text
# explicitly describes that target as a dataset.  This keeps values such as
# EPOCH, MIDS, DOMAIN and POOLID from becoming false domain dependencies.
_DATASET_REFERENCE = re.compile(r"\b([A-Z][A-Z0-9-]*)\s+dataset\b", re.IGNORECASE)


def canonical_json(value: object) -> bytes:
    """Return stable JSON bytes for hashing and deterministic artifacts."""

    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_tree(path: Path, *, exclude_names: set[str] | None = None) -> str:
    """Hash a directory by relative path and file content.

    Paths are sorted and encoded into the digest, so a changed or missing
    cache file cannot be mistaken for the same cache revision.
    """

    exclude_names = exclude_names or {"__pycache__", ".DS_Store"}
    entries: list[tuple[str, str]] = []
    for file_path in sorted(path.rglob("*")):
        if not file_path.is_file():
            continue
        relative_parts = set(file_path.relative_to(path).parts)
        if relative_parts & exclude_names or file_path.suffix == ".pyc":
            continue
        entries.append((file_path.relative_to(path).as_posix(), sha256_file(file_path)))
    return sha256_bytes(canonical_json(entries))


def _text(value: object) -> str:
    return "" if value is None else str(value).strip()


def _core_id(rule: Mapping[str, Any]) -> str:
    direct = rule.get("core_id") or rule.get("Core")
    if isinstance(direct, Mapping):
        direct = direct.get("id") or direct.get("Id")
    return _text(direct)


def _domains(rule: Mapping[str, Any]) -> tuple[str, ...]:
    value = rule.get("domains") or rule.get("Domains") or {}
    if not isinstance(value, Mapping):
        return ()
    included = value.get("Include") or value.get("include") or ()
    if isinstance(included, str):
        included = (included,)
    if not isinstance(included, Sequence):
        return ()
    return tuple(sorted({_text(item) for item in included if _text(item)}))


def _excluded_domains(rule: Mapping[str, Any]) -> tuple[str, ...]:
    value = rule.get("domains") or rule.get("Domains") or {}
    if not isinstance(value, Mapping):
        return ()
    excluded = value.get("Exclude") or value.get("exclude") or ()
    if isinstance(excluded, str):
        excluded = (excluded,)
    if not isinstance(excluded, Sequence):
        return ()
    return tuple(sorted({_text(item) for item in excluded if _text(item)}))


def _related_domains(rule: Mapping[str, Any]) -> tuple[str, ...]:
    datasets = rule.get("datasets") or rule.get("Datasets") or ()
    if not isinstance(datasets, Sequence) or isinstance(datasets, (str, bytes)):
        return ()
    related: set[str] = set()
    for dataset in datasets:
        if not isinstance(dataset, Mapping):
            continue
        domain = (
            dataset.get("domain_name") or dataset.get("domain") or dataset.get("Domain")
        )
        if _text(domain):
            related.add(_text(domain))
    return tuple(sorted(related))


def _condition_dataset_domains(rule: Mapping[str, Any]) -> tuple[str, ...]:
    """Extract study-context domains mentioned by ``get_dataset`` conditions.

    ``datasets`` is the structural dependency field used by older rules.  A
    small but important class of study-wide rules instead declares
    ``domains.Include = ALL`` and checks whether another dataset is present,
    for example CORE-000739 checking for EX.  CORE also uses ``get_dataset``
    for variables, so the target alone is not sufficient evidence.  Require
    the rule description to call the target a dataset and restrict extraction
    to the ALL target scope.
    """

    included = _domains(rule)
    if "ALL" not in included:
        return ()
    conditions = rule.get("conditions") or rule.get("Conditions")
    if conditions is None:
        return ()
    description = _text(rule.get("description") or rule.get("Description"))
    described_datasets = {
        match.group(1).upper() for match in _DATASET_REFERENCE.finditer(description)
    }
    if not described_datasets:
        return ()
    found: set[str] = set()

    def visit(value: object) -> None:
        if isinstance(value, Mapping):
            if _text(value.get("name") or value.get("Name")).lower() == "get_dataset":
                target_value = value.get("value") or value.get("Value")
                if isinstance(target_value, Mapping):
                    target = _text(
                        target_value.get("target") or target_value.get("Target")
                    ).upper()
                    if target in described_datasets:
                        found.add(target)
            for child in value.values():
                visit(child)
        elif isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
            for child in value:
                visit(child)

    visit(conditions)
    return tuple(sorted(found))


def _condition_domain_classes(rule: Mapping[str, Any]) -> tuple[str, ...]:
    """Extract standard domain classes used as ALL-rule study context.

    CORE can derive a missing-domain collection through an operation such as
    ``standard_domains(domain_class=TRIAL DESIGN)`` and then inspect that
    collection in a condition.  The concrete domains are version-specific,
    so classification keeps the class name and the workbook/dependency chain
    expands it using that version's domain guidance.
    """

    if "ALL" not in _domains(rule):
        return ()
    operations = rule.get("operations") or rule.get("Operations")
    if not isinstance(operations, Sequence) or isinstance(operations, (str, bytes)):
        return ()
    serialized_operations = json.dumps(
        operations, ensure_ascii=False, sort_keys=True, default=str
    )
    classes: set[str] = set()
    for operation in operations:
        if not isinstance(operation, Mapping):
            continue
        operator = _text(operation.get("operator") or operation.get("Operator")).lower()
        domain_class = _text(
            operation.get("domain_class") or operation.get("domainClass")
        ).upper()
        operation_id = _text(operation.get("id") or operation.get("Id"))
        if (
            operator == "standard_domains"
            and domain_class
            and operation_id
            and serialized_operations.count(operation_id) > 1
        ):
            classes.add(domain_class)
    return tuple(sorted(classes))


def _dynamic_markers(rule: Mapping[str, Any]) -> tuple[str, ...]:
    serialized = json.dumps(
        rule, ensure_ascii=False, sort_keys=True, default=str
    ).upper()
    return tuple(marker for marker in DYNAMIC_MARKERS if marker in serialized)


def classify_rule(
    rule: Mapping[str, Any], *, standard_version: str, rules_revision: str
) -> dict[str, Any]:
    """Classify one rule conservatively for the comparison gate.

    A ``datasets`` reference is structural evidence of a static cross-domain
    dependency.  Dynamic markers take precedence because their context cannot
    be reduced to a static pair by this stage.  Rules with malformed identity
    or an unusable cross-domain reference are explicit ``UNRESOLVED`` or
    ``BLOCKED`` records rather than silent omissions.
    """

    core_id = _core_id(rule)
    rule_hash = sha256_bytes(canonical_json(rule))
    target_domains = _domains(rule)
    excluded_domains = _excluded_domains(rule)
    related_domains = _related_domains(rule)
    global_context_domains = _condition_dataset_domains(rule)
    global_context_domain_classes = _condition_domain_classes(rule)
    all_related_domains = tuple(sorted(set(related_domains) | set(global_context_domains)))
    markers = _dynamic_markers(rule)
    has_datasets = bool(rule.get("datasets") or rule.get("Datasets"))
    exact_self_reference = (
        bool(target_domains)
        and not markers
        and all(domain in target_domains for domain in all_related_domains)
        and all(
            domain and not domain.endswith("--") and domain != "ALL"
            for domain in target_domains
        )
    )

    if not core_id:
        classification = "UNRESOLVED"
        reason = "Rule has no CORE ID."
    elif markers:
        classification = "DYNAMIC"
        reason = "Rule contains dynamic dependency marker(s)."
    elif exact_self_reference:
        classification = "NON_CROSS_DOMAIN"
        reason = "Dataset references only the target domain."
    elif has_datasets and not related_domains:
        classification = "BLOCKED"
        reason = "Rule declares datasets but no usable related domain."
    elif has_datasets and not target_domains and not excluded_domains:
        classification = "BLOCKED"
        reason = "Cross-domain rule has no target domain pattern."
    elif all_related_domains or global_context_domain_classes:
        classification = "CROSS_DOMAIN_EVIDENCE"
        if global_context_domains:
            reason = (
                "ALL-target rule declares condition-level study context dataset(s): "
                + ", ".join(global_context_domains)
                + "."
            )
        elif global_context_domain_classes:
            reason = (
                "ALL-target rule declares standard domain class context: "
                + ", ".join(global_context_domain_classes)
                + "."
            )
        else:
            reason = "Rule declares a static dataset dependency."
    else:
        classification = "NON_CROSS_DOMAIN"
        reason = "No cross-domain dataset or dynamic dependency structure found."

    target_pattern = ", ".join(target_domains)
    if has_datasets and not target_domains and excluded_domains:
        target_pattern = "ALL EXCEPT " + ", ".join(excluded_domains)
    return {
        "rules_revision": rules_revision,
        "sdtmig_version": standard_version,
        "core_id": core_id,
        "rule_hash": rule_hash,
        "classification": classification,
        "reason": reason,
        "target_domain_pattern": target_pattern,
        "target_domains": list(target_domains),
        "domain_exclusions": list(excluded_domains),
        "related_domains": list(all_related_domains),
        "global_context_domains": list(global_context_domains),
        "global_context_domain_classes": list(global_context_domain_classes),
        "dynamic_markers": list(markers),
        "comparison_eligible": classification in {"CROSS_DOMAIN_EVIDENCE", "DYNAMIC"},
    }


def build_snapshot(
    rules_by_version: Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    rules_revision: str,
    source: Mapping[str, Any],
) -> dict[str, Any]:
    """Build a stable snapshot from one or more SDTMIG ``list-rules`` payloads."""

    normalized: dict[str, list[dict[str, Any]]] = {}
    for version in sorted(rules_by_version):
        seen: set[str] = set()
        records: list[dict[str, Any]] = []
        for raw_rule in rules_by_version[version]:
            if not isinstance(raw_rule, Mapping):
                raise TypeError(f"SDTMIG {version} contains a non-object rule.")
            rule = json.loads(json.dumps(raw_rule, ensure_ascii=False, default=str))
            core_id = _core_id(rule)
            if not core_id:
                raise ValueError(f"SDTMIG {version} contains a rule without CORE ID.")
            if core_id in seen:
                raise ValueError(f"Duplicate CORE ID {core_id} in SDTMIG {version}.")
            seen.add(core_id)
            records.append(
                {
                    "core_id": core_id,
                    "rule_hash": sha256_bytes(canonical_json(rule)),
                    "rule": rule,
                }
            )
        normalized[version] = sorted(records, key=lambda item: item["core_id"])

    raw_payload = {
        version: [item["rule"] for item in records]
        for version, records in normalized.items()
    }
    source_document = dict(source)
    source_document.setdefault("source_pipeline", "core-list-rules")
    source_document["list_rules_sha256"] = sha256_bytes(canonical_json(raw_payload))
    return {
        "schema_version": SNAPSHOT_SCHEMA_VERSION,
        "rules_revision": rules_revision,
        "standard": "SDTMIG",
        "standard_versions": sorted(normalized),
        "source": source_document,
        "rules": normalized,
    }


def build_classification(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    rules_revision = _text(snapshot.get("rules_revision"))
    entries: list[dict[str, Any]] = []
    rules_by_version = snapshot.get("rules")
    if not isinstance(rules_by_version, Mapping):
        raise TypeError("Rules snapshot must contain a rules object.")
    for version in sorted(rules_by_version):
        records = rules_by_version[version]
        if not isinstance(records, Sequence):
            raise TypeError(f"Rules snapshot version {version} is not an array.")
        for record in records:
            if not isinstance(record, Mapping) or not isinstance(
                record.get("rule"), Mapping
            ):
                raise TypeError(
                    f"Rules snapshot version {version} contains an invalid record."
                )
            entry = classify_rule(
                record["rule"],
                standard_version=version,
                rules_revision=rules_revision,
            )
            if record.get("rule_hash") != entry["rule_hash"]:
                raise ValueError(
                    f"Rule hash mismatch for {entry['core_id']} ({version})."
                )
            entries.append(entry)
    entries.sort(key=lambda item: (item["sdtmig_version"], item["core_id"]))
    counts: dict[str, int] = {}
    for entry in entries:
        counts[entry["classification"]] = counts.get(entry["classification"], 0) + 1
    return {
        "schema_version": CLASSIFICATION_SCHEMA_VERSION,
        "rules_revision": rules_revision,
        "source_snapshot_sha256": sha256_bytes(canonical_json(snapshot)),
        "comparison_join_key": [
            "rules_revision",
            "sdtmig_version",
            "target_domain",
            "core_id",
        ],
        "entries": entries,
        "summary": {"total": len(entries), "by_classification": counts},
    }


def validate_snapshot_classification(
    snapshot: Mapping[str, Any], classification: Mapping[str, Any]
) -> None:
    """Fail closed if a rule is silently lost between the two artifacts."""

    snapshot_ids = {
        (version, record.get("core_id"))
        for version, records in (snapshot.get("rules") or {}).items()
        for record in records
    }
    classification_ids = {
        (entry.get("sdtmig_version"), entry.get("core_id"))
        for entry in classification.get("entries", ())
    }
    if snapshot_ids != classification_ids:
        missing = sorted(snapshot_ids - classification_ids)
        extra = sorted(classification_ids - snapshot_ids)
        raise ValueError(
            f"Snapshot/classification ID mismatch; missing={missing}, extra={extra}"
        )


def write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
