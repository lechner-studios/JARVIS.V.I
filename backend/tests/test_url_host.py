from __future__ import annotations

import pytest

from enrichment.sixtyfour_client import _is_url_cell
from identification.pimeyes import PimEyesSearcher
from url_host import host_is, host_is_any, host_of


@pytest.mark.parametrize(
    ("value", "host"),
    [
        ("https://www.linkedin.com/in/alice", "www.linkedin.com"),
        ("HTTPS://LinkedIn.com/in/alice", "linkedin.com"),
        ("linkedin.com/in/alice", "linkedin.com"),
        ("  github.com/alice  ", "github.com"),
        ("https://user:secret@github.com:8443/alice", "github.com"),
        ("https://github.com./alice", "github.com"),
        ("", None),
        ("not a url", "not a url"),
        ("https://[bad", None),
    ],
)
def test_host_of(value: str, host: str | None) -> None:
    assert host_of(value) == host


@pytest.mark.parametrize(
    "url",
    [
        "https://linkedin.com/in/alice",
        "https://www.linkedin.com/in/alice",
        "https://uk.linkedin.com/in/alice",
        "linkedin.com/in/alice",
    ],
)
def test_host_is_accepts_the_domain_and_its_subdomains(url: str) -> None:
    assert host_is(url, "linkedin.com")


@pytest.mark.parametrize(
    "url",
    [
        "https://example.org/linkedin.com/in/alice",
        "https://example.org/?u=https://linkedin.com/in/alice",
        "https://linkedin.com.example.org/in/alice",
        "https://notlinkedin.com/in/alice",
        "https://linkedin.community/in/alice",
        "see linkedin.com/in/alice",
        "",
    ],
)
def test_host_is_rejects_the_domain_outside_the_host(url: str) -> None:
    assert not host_is(url, "linkedin.com")


def test_host_is_any() -> None:
    domains = frozenset({"x.com", "github.com"})
    assert host_is_any("https://x.com/alice", domains)
    assert host_is_any("https://gist.github.com/alice", domains)
    assert not host_is_any("https://www.dropbox.com/s/abc", domains)
    assert not host_is_any("", domains)


# --- callers ---


def test_name_is_still_read_from_a_facebook_profile_path() -> None:
    extract = PimEyesSearcher._extract_name_from_url
    assert extract("https://facebook.com/jane.example", "") == "Jane Example"
    assert extract("https://www.facebook.com/jane.example", "") == "Jane Example"


# Each of these returned "Jane Example" while the check searched the URL text.
@pytest.mark.parametrize(
    "url",
    [
        "https://example.org/x/in/jane-example?ref=linkedin.com",
        "https://linkedin.com.example.org/x/in/jane-example",
        "https://example.org/jane.example?from=facebook.com",
        "https://facebook.com.example.org/jane.example",
    ],
)
def test_name_is_not_read_from_a_url_on_another_host(url: str) -> None:
    assert PimEyesSearcher._extract_name_from_url(url, "") is None


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("https://example.org/profile", True),
        ("linkedin.com/in/alice", True),
        ("www.github.com/alice", True),
        ("twitter.com/alice", True),
        ("Alice works at linkedin.com", False),
        ("example.org/linkedin.com", False),
        ("Engineer", False),
    ],
)
def test_csv_cell_counts_as_url(cell: str, expected: bool) -> None:
    assert _is_url_cell(cell) is expected
