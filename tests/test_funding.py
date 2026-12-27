#!/usr/bin/env python3
"""Regression tests for the account default FUNDING.yml."""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from urllib.parse import urlparse

import yaml

ROOT = Path(__file__).resolve().parents[1]
FUNDING_CANDIDATES = (ROOT / "FUNDING.yml", ROOT / ".github" / "FUNDING.yml")
GITHUB_USERNAME = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
SUPPORTED_KEYS = {
    "github",
    "patreon",
    "open_collective",
    "ko_fi",
    "tidelift",
    "community_bridge",
    "liberapay",
    "issuehunt",
    "lfx_crowdfunding",
    "polar",
    "buy_me_a_coffee",
    "thanks_dev",
    "custom",
}


def find_funding_file() -> Path:
    for path in FUNDING_CANDIDATES:
        if path.is_file():
            return path
    raise FileNotFoundError("FUNDING.yml was not found at the repo root or .github/")


def load_funding(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise AssertionError("FUNDING.yml must parse to a mapping")
    return data


def as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


class FundingFileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = find_funding_file()
        cls.raw = cls.path.read_text(encoding="utf-8")
        cls.data = load_funding(cls.path)

    def test_funding_file_exists(self):
        self.assertTrue(self.path.is_file())

    def test_only_supported_keys(self):
        unknown = sorted(set(self.data) - SUPPORTED_KEYS)
        self.assertEqual(unknown, [], f"unsupported FUNDING.yml keys: {unknown}")

    def test_github_usernames_are_strings(self):
        usernames = as_list(self.data.get("github"))
        self.assertGreaterEqual(len(usernames), 1)
        self.assertLessEqual(len(usernames), 4)
        for username in usernames:
            self.assertIsInstance(
                username,
                str,
                "GitHub usernames must be YAML strings; quote numeric logins",
            )
            self.assertRegex(username, GITHUB_USERNAME)

    def test_numeric_github_username_is_quoted_in_source(self):
        usernames = as_list(self.data.get("github"))
        for username in usernames:
            if isinstance(username, str) and username.isdigit():
                quoted = re.search(
                    rf"""github:\s*(?:\[\s*)?['"]{re.escape(username)}['"]""",
                    self.raw,
                )
                self.assertIsNotNone(
                    quoted,
                    f"numeric GitHub username {username!r} must be quoted in FUNDING.yml",
                )

    def test_custom_urls_are_absolute_http_urls(self):
        urls = as_list(self.data.get("custom"))
        self.assertLessEqual(len(urls), 4)
        for url in urls:
            self.assertIsInstance(url, str)
            parsed = urlparse(url)
            self.assertIn(parsed.scheme, {"http", "https"})
            self.assertTrue(parsed.netloc)

    def test_custom_urls_do_not_duplicate_github_sponsors(self):
        for url in as_list(self.data.get("custom")):
            parsed = urlparse(url)
            host = parsed.netloc.lower()
            path = parsed.path.rstrip("/")
            self.assertFalse(
                host in {"github.com", "www.github.com"} and path.startswith("/sponsors/"),
                "GitHub Sponsors pages belong in the github key, not custom URLs",
            )

    def test_unquoted_numeric_username_is_parsed_as_int(self):
        parsed = yaml.safe_load("github: [2298741867]\n")
        self.assertEqual(parsed["github"], [2298741867])
        self.assertIsInstance(parsed["github"][0], int)

    def test_quoted_numeric_username_is_parsed_as_str(self):
        parsed = yaml.safe_load('github: ["2298741867"]\n')
        self.assertEqual(parsed["github"], ["2298741867"])
        self.assertIsInstance(parsed["github"][0], str)


class ReadmeTests(unittest.TestCase):
    def test_readme_links_to_migrated_notebooks_repo(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://github.com/2298741867/iz-colab-notebooks", readme)
        self.assertNotIn("Copy_of_iZ_WorlD.ipynb", readme)


if __name__ == "__main__":
    unittest.main()
