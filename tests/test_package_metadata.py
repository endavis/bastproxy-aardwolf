"""Tests for the aardwolf package metadata."""

from urllib.parse import urlparse

import aardwolf

REPO_URL = "https://github.com/endavis/bastproxy-aardwolf"


def test_url_is_https_repo_url() -> None:
    parsed = urlparse(aardwolf.__url__)
    assert parsed.scheme == "https"
    assert parsed.netloc
    assert aardwolf.__url__ == REPO_URL


def test_title_is_aardwolf_plugins() -> None:
    assert aardwolf.__title__ == "Aardwolf Plugins"
