"""Resolve single-domain inputs before handing the frozen paths to CORE."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

DATASET_SUFFIXES = frozenset({".xpt", ".sas7bdat"})
WHOLE_DATASETS = frozenset(
    {"RELREC", "RELSPEC", "RELSUB", "POOLDEF", "APRELSUB", "SUPPQUAL"}
)
DOMAIN_NAME = re.compile(r"(?:[A-Z]{2}|(?:SUPP|SQ|AP|SQAP|APFA)[A-Z]{2})\Z")


def dataset_stem(name: str) -> str:
    basename = name.strip().replace("\\", "/").rsplit("/", 1)[-1]
    path = Path(basename)
    return (path.stem if path.suffix.lower() in DATASET_SUFFIXES else basename).upper()


def dataset_domain(name: str) -> str:
    """Recognize CORE's ordinary, supplemented, relationship and split names."""
    stem = dataset_stem(name)
    if not re.fullmatch(r"[A-Z][A-Z0-9]*", stem):
        return ""
    for special in sorted(WHOLE_DATASETS, key=len, reverse=True):
        if stem.startswith(special):
            return special
    for prefix in ("SQAP", "SUPP", "APFA", "SQ", "AP", ""):
        if stem.startswith(prefix):
            domain = stem[: len(prefix) + 2]
            return domain if DOMAIN_NAME.fullmatch(domain) else ""
    return ""


def domain_matches(pattern: str, domain: str) -> bool:
    return domain == pattern or (
        pattern.endswith("--")
        and domain.startswith(pattern[:-2])
        and len(domain) == len(pattern)
    )


def conflicting_domains(paths: Iterable[Path]) -> set[str]:
    grouped: dict[str, list[str]] = {}
    for path in paths:
        stem = dataset_stem(path.name)
        grouped.setdefault(dataset_domain(stem), []).append(stem)
    return {
        domain
        for domain, stems in grouped.items()
        if len(set(stems)) < len(stems) or (domain in stems and len(stems) > 1)
    }


def is_readable(path: Path) -> bool:
    try:
        with path.open("rb") as stream:
            stream.read(1)
    except OSError:
        return False
    return True


def dataset_index(folder: Path) -> dict[str, tuple[Path, ...]]:
    indexed: dict[str, list[Path]] = {}
    for path in sorted(folder.iterdir(), key=lambda p: (p.name.casefold(), p.name)):
        if (
            path.suffix.lower() not in DATASET_SUFFIXES
            or path.is_symlink()
            or not path.is_file()
        ):
            continue
        domain = dataset_domain(path.name)
        if domain:
            indexed.setdefault(domain, []).append(path)
    return {domain: tuple(paths) for domain, paths in indexed.items()}


@dataclass(frozen=True)
class DependencyCatalog:
    revision: str
    versions: dict

    @classmethod
    def load(cls) -> DependencyCatalog:
        root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
        data = json.loads(
            (root / "resources/sdtm-domain-dependencies.json").read_text(
                encoding="utf-8"
            )
        )
        return cls(data["rules_revision"], data["versions"])

    def lookup(self, version: str, domain: str, revision: str) -> dict:
        if revision != self.revision:
            return {}
        entries = self.versions.get(version, {})
        if domain in entries:
            return entries[domain]
        return next(
            (
                entry
                for pattern, entry in entries.items()
                if domain_matches(pattern, domain)
            ),
            {},
        )


@dataclass(frozen=True)
class DomainPreview:
    available: tuple[tuple[str, tuple[Path, ...]], ...]
    target: str
    related: frozenset[str] = frozenset()
    warnings: tuple[str, ...] = ()
    manual: bool = False

    def omitted(self, selected: Iterable[Path]) -> tuple[str, ...]:
        paths = set(selected)
        inventory = dict(self.available)
        return tuple(
            domain
            for domain in sorted(self.related)
            if not set(inventory.get(domain, ())) & paths
            or (
                not conflicting_domains(inventory.get(domain, ()))
                and not set(inventory.get(domain, ())).issubset(paths)
            )
        )


RelationshipReader = Callable[[tuple[Path, ...], str | None], set[str]]


def resolve_preview(
    folder: Path,
    version: str,
    target: str,
    catalog: DependencyCatalog,
    revision: str,
    read_relationships: RelationshipReader,
) -> DomainPreview:
    indexed = dataset_index(folder)
    available = dict(indexed)
    warnings: list[str] = []
    if target and not indexed.get(target):
        warnings.append(f"No readable files found for target domain {target}.")
    elif target and not all(is_readable(path) for path in indexed[target]):
        warnings.append(f"Some files for target domain {target} cannot be read.")
        available[target] = ()
    entry = catalog.lookup(version, target, revision)
    if target and not entry:
        reason = (
            "Rules revision mismatch"
            if revision != catalog.revision
            else "No dependency mapping for this domain"
        )
        warnings.append(
            f"{reason}. Review and select context files manually or use Full Study."
        )
    if entry.get("study_inventory"):
        warnings.append(
            "Study domain presence checks see only the files selected for this run."
        )

    related: set[str] = set(entry.get("related", ()))
    references: set[str] = set()
    # RELREC records with the target's study/subject/relationship key supply further context.
    scans = []
    if entry.get("dynamic") and available.get(target):
        scans.append((available[target], None))
    if target != "RELREC" and "RELREC" in related and available.get("RELREC"):
        scans.append((available["RELREC"], target))
    for paths, anchor in scans:
        if conflicting_domains(paths):
            warnings.append(
                f"Resolve conflicting files for {dataset_domain(paths[0].name)} and review its related domains manually."
            )
            continue
        try:
            references.update(read_relationships(paths, anchor))
        except (OSError, ValueError, subprocess.SubprocessError):
            warnings.append(
                f"Could not read relationships in {', '.join(p.name for p in paths)}. Review context files manually."
            )
    related.update(references)
    if "SUPP--" in related:
        related.remove("SUPP--")
        parents = {code for code in references if len(code) == 2}
        if len(target) == 2:
            parents.add(target)
        related.update(f"SUPP{code}" for code in parents)
        if not parents and target and available.get(target):
            warnings.append(
                "Supplemental domain references could not be resolved automatically."
            )
    for pattern in tuple(related):
        if pattern.endswith("--"):
            related.remove(pattern)
            related.update(
                domain for domain in indexed if domain_matches(pattern, domain)
            )
    related.discard(target)
    for domain in sorted(related & available.keys()):
        paths = available[domain]
        if any(not is_readable(path) for path in paths):
            available[domain] = ()
            warnings.append(
                f"Some files for related domain {domain} cannot be read. Review the study folder."
            )
    return DomainPreview(
        tuple(available.items()),
        target,
        frozenset(related),
        tuple(warnings),
        bool(target and not entry),
    )


# Execute with the configured CORE interpreter. Return domain codes only; relationship keys
# stay inside the local subprocess and are never written to diagnostic output.
_READ_RELATIONSHIPS = """
import json
import sys
from pathlib import Path
import pyreadstat

anchor, *paths = sys.argv[1:]
keys = ('STUDYID', 'USUBJID', 'RELID')
groups = {}
domains = set()
for path in paths:
    reader = pyreadstat.read_xport if Path(path).suffix.lower() == '.xpt' else pyreadstat.read_sas7bdat
    _, metadata = reader(path, metadataonly=True)
    columns = {name.upper(): name for name in metadata.column_names}
    fields = (*keys, 'RDOMAIN') if anchor else ('RDOMAIN',)
    selected = [columns[field] for field in fields]
    offset = 0
    chunk_size = 50000
    while True:
        data, _ = reader(path, row_offset=offset, row_limit=chunk_size, usecols=selected, output_format='dict')
        values = [data[name] for name in selected]
        for *key, value in zip(*values):
            if not isinstance(value, str) or not value.strip():
                continue
            ref = value.strip().upper()
            domains.add(ref)
            if anchor and key[2] not in ('', None):
                groups.setdefault(tuple(key), set()).add(ref)
        if len(values[-1]) < chunk_size:
            break
        offset += chunk_size
if anchor:
    domains = {ref for group in groups.values() if anchor in group for ref in group}
print(json.dumps(sorted(domains)))
"""


def relationship_reader(python: Path) -> RelationshipReader:
    def read(paths: tuple[Path, ...], anchor: str | None) -> set[str]:
        run = subprocess.run(
            [
                str(python),
                "-c",
                _READ_RELATIONSHIPS,
                anchor or "",
                *(str(p) for p in paths),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
            timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return {
            domain
            for domain in json.loads(run.stdout)
            if dataset_domain(domain) == domain
        }

    return read
