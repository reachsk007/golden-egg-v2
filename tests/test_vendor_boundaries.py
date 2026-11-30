"""Check Python sources for vendor dependencies outside the adapter boundary."""

import ast
import os
import re
from pathlib import Path

import pytest

BLOCKED_MODULES = {
    "yfinance", "requests", "httpx", "urllib3", "aiohttp",
    "alpaca", "alpaca_trade_api", "binance", "coinbase", "edgar", "edgartools",
    "finnhub", "fredapi", "massive", "nasdaqdatalink", "norgatedata", "polygon",
    "quandl", "quiverquant", "sec_api", "sec_edgar_downloader",
}
# Keep roots as DNS labels so the checker itself contains no vendor hostname.
VENDOR_DOMAINS = (
    ("yahoo", "com"), ("stooq", "com"), ("sec", "gov"),
    ("clinicaltrials", "gov"), ("fda", "gov"), ("finra", "org"),
    ("stlouisfed", "org"), ("cboe", "com"), ("ark-funds", "com"),
    ("nasdaq", "com"), ("nasdaqdatalink", "com"), ("quandl", "com"),
    ("norgatedata", "com"), ("polygon", "io"), ("massive", "com"),
    ("coinbase", "com"), ("binance", "com"), ("binance", "us"),
    ("cryptocompare", "com"), ("finnhub", "io"), ("financialmodelingprep", "com"),
    ("biopharmcatalyst", "com"), ("rttnews", "com"), ("iposcoop", "com"),
    ("quiverquant", "com"), ("unusualwhales", "com"), ("alpaca", "markets"),
)
HOST_PATTERN = re.compile(
    r"(?<![\w-])(?:"
    + "|".join(re.escape(".".join(labels)) for labels in VENDOR_DOMAINS)
    + r")(?![\w.-])",
    re.IGNORECASE,
)
PROVIDERS = Path("data/providers")
IGNORED_DIRECTORIES = {".git", ".venv", ".pytest_cache", "__pycache__", "build", "dist"}


def _blocked_module(name):
    return name.split(".", 1)[0] in BLOCKED_MODULES


def assert_vendor_boundary(root):
    violations = []
    for directory, subdirs, filenames in os.walk(root):
        folder = Path(directory)
        subdirs[:] = sorted(
            name for name in subdirs
            if name not in IGNORED_DIRECTORIES and (folder / name).relative_to(root) != PROVIDERS
        )
        for filename in sorted(filenames):
            if not filename.endswith(".py"):
                continue
            path = folder / filename
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
                reason = None
                if isinstance(node, ast.Import):
                    blocked = [alias.name for alias in node.names if _blocked_module(alias.name)]
                    if blocked:
                        reason = f"vendor import {', '.join(blocked)}"
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    if _blocked_module(node.module):
                        reason = f"vendor import {node.module}"
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    match = HOST_PATTERN.search(node.value)
                    if match:
                        reason = f"vendor hostname {match[0]}"
                if reason:
                    violations.append(f"{path.relative_to(root)}:{node.lineno}: {reason}")

    assert not violations, "\n".join(violations)


@pytest.mark.parametrize(("source", "message"), [
    ("import yfinance as yf", "vendor import yfinance"),
    ("from requests.sessions import Session", "vendor import requests.sessions"),
    ("import httpx, urllib3, aiohttp", "vendor import httpx, urllib3, aiohttp"),
    ("from nasdaqdatalink import get", "vendor import nasdaqdatalink"),
    (f'URL = "https://data.{".".join(("sec", "gov"))}/submissions"', "vendor hostname"),
])
def test_guard_rejects_bad_module_and_allows_adapters(tmp_path, source, message):
    module = tmp_path / "bad.py"
    module.write_text(source)
    with pytest.raises(AssertionError, match=re.escape(message)):
        assert_vendor_boundary(tmp_path)

    adapter_directory = tmp_path / PROVIDERS
    adapter_directory.mkdir(parents=True)
    module.rename(adapter_directory / "adapter.py")
    assert_vendor_boundary(tmp_path)


def test_real_tree_respects_vendor_boundary():
    assert_vendor_boundary(Path(__file__).resolve().parents[1])
