#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

for tool in git uv; do
    if ! command -v "$tool" >/dev/null; then
        printf 'Install %s and ensure it is on PATH. See README.md.\n' "$tool" >&2
        exit 1
    fi
done

uv python install 3.11
uv sync --locked --python 3.11
uv run --locked pytest
