from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from functools import cached_property
from pathlib import Path
from types import MappingProxyType

from ..domain_validation import (
    conflicting_domains,
    dataset_domain,
    dataset_stem,
    is_readable,
)
from ..manifest import SUPPORTED_STANDARD_VERSIONS

DOMAIN_PATTERN = re.compile(r"(?:[A-Z][A-Z]|SUPP[A-Z][A-Z]|RELREC)\Z")
SUPPORTED_DATASET_SUFFIXES = frozenset({".xpt", ".sas7bdat"})


class RuleStatus(StrEnum):
    SUCCESS = "SUCCESS"
    SKIPPED = "SKIPPED"
    ISSUE_REPORTED = "ISSUE REPORTED"
    EXECUTION_ERROR = "EXECUTION ERROR"


class RunStatus(StrEnum):
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


@dataclass(frozen=True)
class ValidationRequest:
    source_path: Path
    standard_version: str
    domain: str = ""
    define_xml_path: Path | None = None
    controlled_terminology: tuple[str, ...] = ()
    dictionary_paths: Mapping[str, Path] = field(
        default_factory=lambda: MappingProxyType({})
    )
    single_domain: bool = False
    selected_dataset_paths: tuple[Path, ...] | None = None
    available_domains: tuple[str, ...] = ()
    missing_domains: tuple[str, ...] = ()
    coverage_warnings: tuple[str, ...] = ()

    def validate(self) -> None:
        if self.standard_version not in SUPPORTED_STANDARD_VERSIONS:
            raise ValueError(f"Unsupported SDTMIG version: {self.standard_version}.")
        if not self.source_path.is_dir():
            raise ValueError(f"SDTM dataset folder does not exist: {self.source_path}")
        normalized_domain = self.domain.strip().upper()
        if self.single_domain:
            self._validate_single_domain()
        elif normalized_domain and not DOMAIN_PATTERN.fullmatch(normalized_domain):
            raise ValueError(
                "Domain must be two letters, SUPP plus two letters, or RELREC."
            )
        if not self.dataset_paths:
            raise ValueError("SDTM dataset folder contains no XPT or SAS7BDAT files.")
        if self.define_xml_path is not None and not self.define_xml_path.is_file():
            raise ValueError(f"Define-XML does not exist: {self.define_xml_path}")
        for dictionary, path in self.dictionary_paths.items():
            if not path.exists():
                raise ValueError(f"{dictionary} dictionary path does not exist: {path}")

    def _validate_single_domain(self) -> None:
        target = self.normalized_domain
        paths = self.selected_dataset_paths or ()
        if not target or dataset_domain(target) != target:
            raise ValueError("Select a target domain.")
        if not any(dataset_domain(path.name) == target for path in paths):
            raise ValueError(f"Select readable files for target domain {target}.")
        root = self.source_path.resolve()
        for path in paths:
            if (
                path.is_symlink()
                or path.parent.resolve() != root
                or path.suffix.casefold() not in SUPPORTED_DATASET_SUFFIXES
                or not dataset_domain(path.name)
                or not path.is_file()
                or not is_readable(path)
            ):
                raise ValueError(
                    f"Selected dataset is unavailable: {path.name}. Refresh the files and try again."
                )
        conflicts = conflicting_domains(paths)
        if conflicts:
            raise ValueError(
                f"Resolve overlapping files for {', '.join(sorted(conflicts))}."
            )

    @property
    def scope(self) -> str:
        return (
            "single-sdtm-domain-validation"
            if self.single_domain
            else "full-sdtm-study-validation"
        )

    @property
    def scope_label(self) -> str:
        return (
            f"Single Domain · {self.normalized_domain}"
            if self.single_domain
            else "Full Study"
        )

    @property
    def dataset_paths(self) -> tuple[Path, ...]:
        """Return direct child SDTM datasets in deterministic order."""

        if self.selected_dataset_paths is not None:
            return self.selected_dataset_paths
        if not self.source_path.is_dir():
            return ()
        return tuple(
            sorted(
                (
                    path
                    for path in self.source_path.iterdir()
                    if path.is_file()
                    and not path.name.startswith("._")
                    and path.suffix.casefold() in SUPPORTED_DATASET_SUFFIXES
                ),
                key=lambda path: path.name.casefold(),
            )
        )

    def dataset_path_for_name(self, dataset: str) -> Path | None:
        """Resolve a CORE dataset identifier to one source file."""

        candidate = Path(dataset.strip()).name.casefold()
        if not candidate:
            return None
        matches = tuple(
            path
            for path in self.dataset_paths
            if path.name.casefold() == candidate
            or path.stem.casefold() == Path(candidate).stem.casefold()
        )
        return matches[0] if len(matches) == 1 else None

    @property
    def normalized_domain(self) -> str:
        return self.domain.strip().upper()

    def reported_domain(self, dataset: str) -> str:
        """Resolve a CORE filename or logical dataset name against the run inputs."""
        return self._reported_domains.get(dataset_stem(dataset), "")

    @cached_property
    def _reported_domains(self) -> dict[str, str]:
        mapping = {}
        for path in self.dataset_paths:
            domain = dataset_domain(path.name)
            if domain:
                mapping[dataset_stem(path.name)] = domain
                mapping[domain] = domain
        return mapping


@dataclass(frozen=True)
class StagedValidationJob:
    run_id: str
    request: ValidationRequest
    run_dir: Path
    input_dir: Path
    output_dir: Path
    logs_dir: Path
    supplemental_dir: Path
    staged_dataset_path: Path
    staged_define_path: Path | None
    manifest_path: Path
    source_sha256: str


@dataclass(frozen=True)
class ValidationFailure:
    message: str
    run_dir: Path | None = None


@dataclass(frozen=True)
class ValidationIssue:
    dataset: str
    row: int
    usubjid: str
    variables: tuple[str, ...]
    values: tuple[str, ...]


@dataclass(frozen=True)
class RuleOutcome:
    core_id: str
    status: RuleStatus
    message: str
    skip_reason: str = ""
    issues: tuple[ValidationIssue, ...] = ()


@dataclass(frozen=True)
class ValidationResult:
    run_id: str
    request: ValidationRequest
    status: RunStatus
    outcomes: tuple[RuleOutcome, ...]
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    finished_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    engine_id: str = "development-fake-engine"
    engine_version: str = "development"
    rules_source: str = "development-fake-rules"
    rules_revision: str = "development"
    rules_sha256: str = ""
    source_sha256: str = ""
    run_dir: Path | None = None
    native_report_paths: tuple[Path, ...] = ()
    result_store_path: Path | None = None

    @property
    def issue_count(self) -> int:
        return sum(len(outcome.issues) for outcome in self.outcomes)

    def issue_in_scope(self, issue: ValidationIssue) -> bool:
        request = self.request
        return (
            not request.single_domain
            or request.reported_domain(issue.dataset) == request.normalized_domain
        )

    @cached_property
    def displayed_issue_count(self) -> int:
        if not self.request.single_domain:
            return self.issue_count
        return sum(
            self.issue_in_scope(issue)
            for outcome in self.outcomes
            for issue in outcome.issues
        )
