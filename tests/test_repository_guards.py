import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
TRIAL_LOG = "research/trials.csv"
BASE_TRIALS = b"header\r\nrow one\r\nrow two\r\n"


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def write(repo, name, content):
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def commit(repo):
    git(repo, "add", "-A")
    git(repo, "commit", "--allow-empty", "-qm", "fixture")


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "Fixture")
    git(tmp_path, "config", "user.email", "fixture@example.test")
    git(tmp_path, "config", "core.autocrlf", "false")
    write(tmp_path, TRIAL_LOG, BASE_TRIALS)
    commit(tmp_path)
    return tmp_path


def run_guard(repo, script):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), "HEAD^"],
        cwd=repo, capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize(("content", "code"), [
    (BASE_TRIALS, 0),
    (BASE_TRIALS + b"row three\r\n", 0),
    (BASE_TRIALS.replace(b"one", b"edited"), 1),
    (BASE_TRIALS.replace(b"row one\r\n", b""), 1),
    (b"header\r\nrow two\r\nrow one\r\n", 1),
    (BASE_TRIALS.replace(b"\r\n", b"\n"), 1),
    (None, 1),
])
def test_append_only_trials(repo, content, code):
    if content is None:
        (repo / TRIAL_LOG).unlink()
    else:
        write(repo, TRIAL_LOG, content)
    commit(repo)
    result = run_guard(repo, "check_trials_append_only.py")
    assert result.returncode == code, result.stderr


@pytest.mark.parametrize(("name", "content", "message"), [
    ("raw disguise.txt", b"abc\x00def", "binary"),
    ("tests/fixtures/unsafe.txt", b"abc\x00def", "binary"),
    ("uv.lock", b"a" * (1024 * 1024 + 1), "1 MiB"),
    ("data/raw/part.txt", b"text", "restricted path"),
    ("data/captures/part.txt", b"text", "restricted path"),
    ("data/vendor/part.txt", b"text", "restricted path"),
    ("data/registry/part.txt", b"text", "restricted path"),
    ("reports/private/part.txt", b"text", "restricted path"),
    ("tests/fixtures/local.duckdb.wal", b"text", "restricted extension"),
    ("data/part.parquet", b"text", "restricted extension"),
    ("data/part.arrow", b"text", "restricted extension"),
    ("data/part.sqlite3", b"text", "restricted extension"),
])
def test_file_policy_rejects_added_blobs(repo, name, content, message):
    write(repo, name, content)
    commit(repo)
    result = run_guard(repo, "check_file_policy.py")
    assert result.returncode == 1, result
    assert name in result.stderr and message in result.stderr


def test_file_policy_allows_text_and_ignores_removed_paths(repo):
    write(repo, "data/raw/old.txt", b"old")
    commit(repo)
    (repo / "data/raw/old.txt").unlink()
    write(repo, TRIAL_LOG, BASE_TRIALS + b"row three\r\n")
    write(repo, "tests/fixtures/sample.csv", b"text")
    write(repo, "uv.lock", b"version = 1")
    write(repo, "docs/limit.md", b"a" * (1024 * 1024))
    commit(repo)
    result = run_guard(repo, "check_file_policy.py")
    assert result.returncode == 0, result.stderr
