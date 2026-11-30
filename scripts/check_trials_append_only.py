"""Reject changes to existing trial ledger lines in committed Git snapshots."""

import argparse
import subprocess
import sys

LEDGER = "research/trials.csv"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_ref")
    args = parser.parse_args()

    try:
        base = subprocess.check_output(
            ["git", "rev-parse", "--verify", "--end-of-options", f"{args.base_ref}^{{commit}}"]
        ).decode().strip()
        previous = subprocess.check_output(["git", "show", f"{base}:{LEDGER}"])
        current = subprocess.check_output(["git", "show", f"HEAD:{LEDGER}"])
    except subprocess.CalledProcessError:
        print(f"Could not read {LEDGER} in both commits", file=sys.stderr)
        return 1

    if current != previous and (not previous.endswith(b"\n") or not current.startswith(previous)):
        print(f"{LEDGER} is append-only. Preserve every existing line byte-for-byte.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
