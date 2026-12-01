# RESEARCH: Considered urllib.parse (stdlib), tldextract and yarl
# DECISION: Using urllib.parse — the callers compare against fixed domains
#   they name themselves, so no public-suffix list or new dependency is needed
# ALT: tldextract if a caller ever has to find the registered domain of an
#   arbitrary host
"""Compare the host of a URL with a domain.

A test such as ``"linkedin.com" in url`` is true for any URL that carries those
characters anywhere: ``https://example.org/linkedin.com/in/x``,
``https://linkedin.com.example.org/`` or, for ``"x.com"``, every address on
``dropbox.com``. These helpers read the host out of the URL and compare that.
"""
from __future__ import annotations

from urllib.parse import urlsplit


def host_of(value: str) -> str | None:
    """Return the lower-case host of a URL, or None when it has none.

    Accepts a URL without a scheme (``linkedin.com/in/x``), as spreadsheet
    cells and scraped text often hold them.
    """
    text = value.strip()
    if not text:
        return None
    if "://" not in text:
        text = "//" + text
    try:
        host = urlsplit(text).hostname
    except ValueError:
        return None
    return host.rstrip(".").lower() if host else None


def host_is(value: str, domain: str) -> bool:
    """True when the URL's host is ``domain`` or a subdomain of it."""
    host = host_of(value)
    return host is not None and (host == domain or host.endswith("." + domain))


def host_is_any(value: str, domains: set[str] | frozenset[str]) -> bool:
    """True when the URL's host is one of ``domains`` or a subdomain of one."""
    host = host_of(value)
    if host is None:
        return False
    return any(host == domain or host.endswith("." + domain) for domain in domains)
