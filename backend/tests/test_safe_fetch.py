from __future__ import annotations

import pytest

from capture.safe_fetch import UnsafeUrlError, assert_public_http_url


@pytest.mark.anyio
@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://localhost:8000/api/health",
        "http://[::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://10.1.2.3/",
        "http://172.16.0.1/",
        "http://192.168.1.10/",
        "http://169.254.169.254/latest/meta-data/",
        "http://100.64.0.1/",
        "http://0.0.0.0/",
        "http://224.0.0.1/",
        "ftp://1.1.1.1/x.jpg",
        "file:///etc/passwd",
        "https:///no-host",
        "http://1.1.1.1:notaport/",
    ],
)
async def test_rejects_non_public_or_non_http(url: str) -> None:
    with pytest.raises(UnsafeUrlError):
        await assert_public_http_url(url)


@pytest.mark.anyio
@pytest.mark.parametrize("url", ["https://1.1.1.1/photo.jpg", "http://[2606:4700:4700::1111]/x"])
async def test_accepts_public_ip_literals(url: str) -> None:
    await assert_public_http_url(url)
