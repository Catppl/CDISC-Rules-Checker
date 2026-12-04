import sys


def _load_release_arguments() -> list[str]:
    from cdisc_rules_checker.release_manifest import (
        ReleaseManifestError,
        find_release_manifest,
        load_release_manifest,
    )

    manifest_path = find_release_manifest()
    if manifest_path is None:
        return []
    try:
        return list(load_release_manifest(manifest_path).resolved_arguments)
    except ReleaseManifestError as error:
        print(
            f"CDISC Rules Checker release configuration error: {error}",
            file=sys.stderr,
        )
        raise SystemExit(2) from error


if __name__ == "__main__":
    if sys.argv[1:] == ["--smoke-test"]:
        raise SystemExit(0)
    if sys.argv[1:] == ["--probe-json"] or not any(
        argument in sys.argv[1:] for argument in ("--core-root", "--runtime-mode")
    ):
        sys.argv[1:1] = _load_release_arguments()
    from cdisc_rules_checker.app import main

    raise SystemExit(main())
