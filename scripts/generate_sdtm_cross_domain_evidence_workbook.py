"""Generate a rules-evidence candidate workbook in staging.

The workbook is deliberately a candidate artifact.  The script never writes
the active workbook or dependency JSON under ``resources/``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from rules_evidence_workbook import build_candidate_workbook


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build a traceable SDTMIG evidence workbook candidate in staging."
    )
    parser.add_argument("--core-python", type=Path)
    parser.add_argument("--core-script", type=Path)
    parser.add_argument("--cache-path", type=Path, required=True)
    parser.add_argument("--rules-revision", required=True)
    parser.add_argument("--previous-workbook", type=Path, required=True)
    parser.add_argument("--snapshot-output", type=Path, required=True)
    parser.add_argument("--classification-output", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rules-json", type=Path)
    return parser


def _assert_staging(path: Path) -> None:
    resolved = path.resolve()
    resources = (ROOT / "resources").resolve()
    if resolved == resources or resources in resolved.parents:
        raise ValueError(
            f"Candidate output must not write active resources: {resolved}"
        )


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    for path in (
        arguments.snapshot_output,
        arguments.classification_output,
        arguments.output,
    ):
        _assert_staging(path)
    if not arguments.previous_workbook.is_file():
        raise SystemExit(
            f"Previous workbook was not found: {arguments.previous_workbook}"
        )

    command = [
        sys.executable,
        str(ROOT / "scripts/generate_rules_snapshot.py"),
        "--cache-path",
        str(arguments.cache_path),
        "--rules-revision",
        arguments.rules_revision,
        "--snapshot-output",
        str(arguments.snapshot_output),
        "--classification-output",
        str(arguments.classification_output),
    ]
    if arguments.rules_json:
        command.extend(["--rules-json", str(arguments.rules_json)])
    else:
        if not arguments.core_python or not arguments.core_script:
            raise SystemExit(
                "--core-python and --core-script are required without --rules-json."
            )
        command.extend(
            [
                "--core-python",
                str(arguments.core_python),
                "--core-script",
                str(arguments.core_script),
            ]
        )
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode:
        if completed.stdout:
            print(completed.stdout, file=sys.stderr, end="")
        if completed.stderr:
            print(completed.stderr, file=sys.stderr, end="")
        raise subprocess.CalledProcessError(completed.returncode, command)

    snapshot_sha256 = _sha256(arguments.snapshot_output.resolve())
    classification_sha256 = _sha256(arguments.classification_output.resolve())
    result = build_candidate_workbook(
        previous_workbook=arguments.previous_workbook.resolve(),
        snapshot_path=arguments.snapshot_output.resolve(),
        classification_path=arguments.classification_output.resolve(),
        output_path=arguments.output.resolve(),
        rules_revision=arguments.rules_revision,
        snapshot_sha256=snapshot_sha256,
        classification_sha256=classification_sha256,
        generator="scripts/generate_sdtm_cross_domain_evidence_workbook.py",
        root=ROOT,
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
