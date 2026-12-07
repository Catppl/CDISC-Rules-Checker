"""Print a compact, human-readable view of one CORE ID logical index entry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURRENT_POINTER = ROOT / "resources/rule-evidence/index.json"


def resolve_index_path(
    index: Path | None,
    *,
    pointer_path: Path = CURRENT_POINTER,
    root: Path = ROOT,
) -> Path:
    """Resolve explicit historical index or the sole current pointer."""

    if index is not None:
        resolved = index.resolve()
        if not resolved.is_file():
            raise ValueError(f"CORE index was not found: {resolved}")
        return resolved
    if not pointer_path.is_file():
        raise ValueError(
            "Current CORE index is unavailable: resources/rule-evidence/index.json "
            "has not been promoted. Use --index for an explicit historical index."
        )
    pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    if pointer.get("promotion_state") != "PROMOTED":
        raise ValueError("Current CORE index pointer is not PROMOTED.")
    index_path = pointer.get("core_index_path")
    if not index_path:
        for role, artifact in (pointer.get("artifacts") or {}).items():
            if role in {"core-index", "revision-core-index"}:
                index_path = artifact.get("path")
                break
    if not index_path:
        raise ValueError("Current pointer does not reference a core-index path.")
    resolved = (root / index_path).resolve()
    if not resolved.is_file():
        raise ValueError(f"Current CORE index was not found: {resolved}")
    return resolved


def format_evidence_line(entry: dict[str, object]) -> str:
    """Format one entry for both historical and post-run index schemas."""

    source = entry.get("evidence_source")
    if isinstance(source, dict):
        evidence = f"{source.get('sheet', '?')} row {source.get('row', '?')}"
    else:
        evidence = "post-run core-index (no Excel evidence reference)"
    validation = entry.get("validation") or {}
    if not isinstance(validation, dict):
        validation = {}
    comparison = validation.get("comparison") or {}
    if not isinstance(comparison, dict):
        comparison = {}
    status = (
        comparison.get("status")
        or validation.get("comparison_status")
        or validation.get("status")
        or ""
    )
    return (
        f"- {entry.get('sdtmig_version', '?')} {entry.get('target_domain', '?')} "
        f"{entry.get('scenario_id', '?')} evidence={evidence} "
        f"related={entry.get('related_domain') or ','.join(entry.get('related_domains', []))} "
        f"fixture={entry.get('fixture_type', '?')} status={status}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_id")
    parser.add_argument(
        "--index",
        type=Path,
        help="Explicit historical index. Without it, resolve resources/rule-evidence/index.json.",
    )
    args = parser.parse_args()
    try:
        index_path = resolve_index_path(args.index)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    index = json.loads(index_path.read_text(encoding="utf-8"))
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
        print(format_evidence_line(entry))


if __name__ == "__main__":
    main()
