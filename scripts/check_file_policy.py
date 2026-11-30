"""Reject disallowed paths, large blobs and binary files in a committed diff."""

import argparse
import os
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import PurePosixPath

RESTRICTED_PREFIXES = (
    "data/raw/", "data/captures/", "data/vendor/", "data/registry/", "reports/private/",
)
RESTRICTED_EXTENSIONS = ("*.parquet", "*.duckdb*", "*.arrow", "*.sqlite*")
TEXT_ALLOWLIST = {"uv.lock", "research/trials.csv"}
MAX_BYTES = 1024 * 1024
BINARY_SAMPLE_BYTES = 8192


def path_violation(path: str) -> str | None:
    if path.startswith(RESTRICTED_PREFIXES):
        return "restricted path"
    if any(fnmatchcase(PurePosixPath(path).name.lower(), pattern) for pattern in RESTRICTED_EXTENSIONS):
        return "restricted extension"
    return None


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_ref")
    args = parser.parse_args()
    failed = False

    try:
        base = git("rev-parse", "--verify", "--end-of-options", f"{args.base_ref}^{{commit}}").decode().strip()
        changes = git("diff", "--name-only", "-z", "--no-renames", "--diff-filter=AMT", base, "HEAD", "--")
        for raw_path in changes.split(b"\0"):
            if not raw_path:
                continue
            path = os.fsdecode(raw_path)
            allowed_text = path in TEXT_ALLOWLIST or path.startswith("tests/fixtures/")
            reason = path_violation(path)
            if reason is None:
                blob = f"HEAD:{path}"
                if git("cat-file", "-t", blob).strip() != b"blob":
                    reason = "expected a file blob"
                elif int(git("cat-file", "-s", blob)) > MAX_BYTES:
                    reason = "file exceeds 1 MiB"
                elif b"\0" in git("cat-file", "blob", blob)[:BINARY_SAMPLE_BYTES]:
                    reason = "binary content"
            if reason:
                note = " (text allowlist still requires size, format and path checks)" if allowed_text else ""
                print(f"{path!r}: {reason}{note}", file=sys.stderr)
                failed = True
    except subprocess.CalledProcessError:
        return 1
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
