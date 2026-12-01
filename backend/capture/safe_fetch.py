"""Download an image from a caller-supplied URL without reaching internal hosts.

The capture endpoints accept an image URL from the request body. Fetching it
as-is lets a caller make this server request loopback, private-network or
cloud-metadata addresses (server-side request forgery). fetch_public_image()
accepts only http(s) URLs whose host resolves to public addresses, does not
follow redirects, and caps the response size.

The address check runs before the request, so a host that changes its DNS
answer between the check and the connection is not covered.
"""

from __future__ import annotations

import asyncio
import ipaddress
import socket
from urllib.parse import urlsplit

import httpx

MAX_IMAGE_BYTES = 20 * 1024 * 1024


class UnsafeUrlError(ValueError):
    """The URL is not an http(s) URL on a public address, or the body is too large."""


def _is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%", 1)[0])
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


async def assert_public_http_url(url: str) -> None:
    """Raise UnsafeUrlError unless url is http(s) and its host resolves only to public IPs."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise UnsafeUrlError("only http and https URLs are accepted")
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
    except ValueError as exc:
        raise UnsafeUrlError("invalid port") from exc

    try:
        infos = await asyncio.get_running_loop().getaddrinfo(
            parts.hostname, port, type=socket.SOCK_STREAM
        )
    except socket.gaierror as exc:
        raise UnsafeUrlError("host does not resolve") from exc

    if not infos or not all(_is_public(info[4][0]) for info in infos):
        raise UnsafeUrlError("URL does not resolve to a public address")


async def fetch_public_image(
    url: str, *, timeout: float = 30.0, max_bytes: int = MAX_IMAGE_BYTES
) -> tuple[bytes, str]:
    """Return (body, content-type header) for a public http(s) URL.

    Raises UnsafeUrlError for a rejected URL or an oversized body, and httpx
    errors for transport failures and non-2xx responses (redirects included,
    since they are not followed).
    """
    await assert_public_http_url(url)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        declared = resp.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > max_bytes:
            raise UnsafeUrlError("image is too large")
        data = resp.content
        if len(data) > max_bytes:
            raise UnsafeUrlError("image is too large")
        return data, resp.headers.get("content-type", "image/jpeg")
