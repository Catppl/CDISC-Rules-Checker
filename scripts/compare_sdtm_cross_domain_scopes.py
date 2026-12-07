"""Normalize and compare target-only, mapped-context and full-study results."""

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


def _normalized_status(value: object) -> str:
    """Normalize CORE outcome status without changing its semantic category."""

    return " ".join(
        _text(value).upper().replace("_", " ").replace("-", " ").split()
    )


_EXECUTION_FAILURE_STATUSES = {
    "",
    "ERROR",
    "FAILED",
    "EXECUTION ERROR",
    "EXECUTION FAILED",
    "ENGINE ERROR",
    "RUNTIME ERROR",
    "ABORTED",
    "CANCELLED",
    "CANCELED",
    "CRASHED",
    "TIMEOUT",
    "TIMED OUT",
    "UNAVAILABLE",
    "UNEXECUTED",
    "NOT RUN",
}


def _is_execution_failure(value: object) -> bool:
    """Return true only for explicit missing/failure execution outcomes.

    ``SKIPPED``, ``SUCCESS`` and ``ISSUE REPORTED`` are valid CORE semantic
    outcomes and must remain comparable.  Unknown non-failure statuses are
    also preserved for the existing status/reason comparison rather than being
    guessed as failures.
    """

    status = _normalized_status(value)
    return (
        status in _EXECUTION_FAILURE_STATUSES
        or status.endswith((" ERROR", " FAILED"))
    )


def _assert_staging(path: Path) -> None:
    resolved = path.resolve()
    resources = (ROOT / "resources").resolve()
    if resolved == resources or resources in resolved.parents:
        raise ValueError(
            f"Comparison output must not write active resources: {resolved}"
        )


def _issue_identity(issue: dict[str, Any]) -> tuple[Any, ...]:
    return (
        _text(issue.get("core_id")),
        _text(issue.get("dataset")),
        issue.get("row"),
        _text(issue.get("usubjid")),
    )


def _stable_issue_identity(issue: dict[str, Any]) -> tuple[Any, ...]:
    """Identity fields that survive dataset-union row re-numbering."""

    return (
        _text(issue.get("core_id")),
        _text(issue.get("dataset")),
        _text(issue.get("usubjid")),
        tuple(issue.get("variables") or ()),
        tuple(issue.get("values") or ()),
    )


def _scope_outcome(scope: dict[str, Any], core_id: str) -> dict[str, Any] | None:
    outcomes = scope.get("core_outcomes") or {}
    outcome = outcomes.get(core_id)
    if not isinstance(outcome, dict):
        return None
    issues = outcome.get("target_issues") or []
    return {
        "status": _text(outcome.get("status")),
        "reason": _text(outcome.get("skip_reason") or outcome.get("reason")),
        "target_issues": sorted(
            [issue for issue in issues if isinstance(issue, dict)],
            key=_issue_identity,
        ),
        "target_issue_identity": sorted(
            [_issue_identity(issue) for issue in issues if isinstance(issue, dict)]
        ),
    }


def _find_actual(
    actual: dict[str, Any], entry: dict[str, Any]
) -> dict[str, Any] | None:
    version = entry["sdtmig_version"]
    target = entry["target_domain"]
    candidates = [
        item
        for item in actual.get("results", [])
        if _text(item.get("sdtmig_version")) == version
        and _text(item.get("target_domain")) == target
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda item: _text(item.get("scenario_id")))
    return candidates[0]


def _status_for(
    target_only: dict[str, Any] | None,
    mapped: dict[str, Any] | None,
    full: dict[str, Any] | None,
) -> tuple[str, str]:
    if mapped is None or full is None:
        return "UNCOVERED", "Mapped-context or full-study result is missing."
    if _is_execution_failure(mapped.get("status")) or _is_execution_failure(
        full.get("status")
    ):
        return (
            "BLOCKED",
            "Mapped-context or full-study rule outcome has an explicit execution failure status.",
        )
    if mapped["target_issue_identity"] != full["target_issue_identity"]:
        mapped_stable = sorted(
            _stable_issue_identity(issue)
            for issue in mapped.get("target_issues", [])
        )
        full_stable = sorted(
            _stable_issue_identity(issue) for issue in full.get("target_issues", [])
        )
        if mapped_stable == full_stable:
            return (
                "EXPECTED_CONTEXT_DIFFERENCE",
                "Target issue identity matches except for scope-dependent row offsets.",
            )
        return (
            "DIFFERENCE",
            "Mapped-context and full-study target issue identity differs.",
        )
    if mapped["status"] != full["status"] or mapped["reason"] != full["reason"]:
        return (
            "EXPECTED_CONTEXT_DIFFERENCE",
            "Target issue identity matches; native status/reason differs.",
        )
    if (
        target_only is not None
        and target_only["target_issue_identity"] != full["target_issue_identity"]
    ):
        return (
            "EXPECTED_CONTEXT_DIFFERENCE",
            "Target-only differs because context scope is intentionally reduced.",
        )
    return "MATCH", "Mapped-context reproduces full-study target behavior."


def build_comparison(
    *, comparison_set_path: Path, actual_results_path: Path, output_path: Path
) -> dict[str, Any]:
    """Compare actual CORE output against the snapshot-driven comparison set."""

    _assert_staging(output_path)
    comparison_set_path = comparison_set_path.resolve()
    actual_results_path = actual_results_path.resolve()
    comparison_set = json.loads(comparison_set_path.read_text(encoding="utf-8"))
    actual = json.loads(actual_results_path.read_text(encoding="utf-8"))
    revision = _text(comparison_set.get("rules_revision"))
    if revision != _text(actual.get("rules_revision")):
        raise ValueError("Comparison set and actual results revisions do not match.")
    entries: list[dict[str, Any]] = []
    for rule_entry in comparison_set.get("entries", []):
        actual_scenario = _find_actual(actual, rule_entry)
        scopes = {
            _text(scope.get("scope")): scope
            for scope in (actual_scenario or {}).get("scopes", [])
            if isinstance(scope, dict)
        }
        normalized = {
            name: _scope_outcome(scopes[name], rule_entry["core_id"])
            for name in ("target-only", "mapped-context", "full-study")
            if name in scopes
        }
        fixture_status = _text(rule_entry.get("fixture_declaration_status"))
        if fixture_status in {"BLOCKED", "UNEXECUTED"} and actual_scenario is None:
            status = "BLOCKED"
            reason = (
                "Expected target domain has no executable fixture; the missing "
                "fixture is not treated as an unobserved PASS."
            )
        else:
            status, reason = _status_for(
                normalized.get("target-only"),
                normalized.get("mapped-context"),
                normalized.get("full-study"),
            )
        entries.append(
            {
                **rule_entry,
                "scenario_id": (actual_scenario or {}).get("scenario_id"),
                "actual": normalized,
                "comparison_status": status,
                "comparison_reason": reason,
            }
        )
    summary = {
        status: sum(entry["comparison_status"] == status for entry in entries)
        for status in sorted({entry["comparison_status"] for entry in entries})
    }
    payload = {
        "schema_version": 1,
        "rules_revision": revision,
        "source_pipeline": "rules-snapshot-comparison",
        "comparison_set": _relative(comparison_set_path),
        "comparison_set_sha256": sha256_file(comparison_set_path),
        "actual_results": _relative(actual_results_path),
        "actual_results_sha256": sha256_file(actual_results_path),
        "entries": entries,
        "summary": summary,
        "unexplained": sum(
            entry["comparison_status"] in {"DIFFERENCE", "UNCOVERED", "BLOCKED"}
            for entry in entries
        ),
    }
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(output_path, payload)
    return {
        "output": _relative(output_path),
        "rules_revision": revision,
        "entry_count": len(entries),
        "summary": summary,
        "unexplained": payload["unexplained"],
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compare the three CORE validation scopes."
    )
    parser.add_argument("--comparison-set", type=Path, required=True)
    parser.add_argument("--actual-results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    result = build_comparison(
        comparison_set_path=arguments.comparison_set,
        actual_results_path=arguments.actual_results,
        output_path=arguments.output,
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
