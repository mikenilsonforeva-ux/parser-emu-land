import pytest
import requests

from app.core.errors import (
    AccessBlockedError,
    Cancelled,
    UnexpectedContentError,
)
from app.core.http_client import HttpClient
from app.platforms import GenesisPlatform, PSXPlatform

# Синтетический образец: только признак Anubis, не копия страницы сайта.
BLOCKED = (
    b"<!doctype html><html><img src="
    b"'/.within.website/x/cmd/anubis/static/img/reject.webp'></html>"
)
SEVEN_ZIP = b"7z\xbc\xaf\x27\x1c" + b"data" * 100_000


@pytest.mark.parametrize("status", [200, 403])
def test_blocked_page_is_reported(server, status):
    server.routes["/page"] = (status, {"Content-Type": "text/html"}, BLOCKED)
    with pytest.raises(AccessBlockedError):
        HttpClient().get_text(server.base + "/page")


@pytest.mark.parametrize(
    "content_type, body, error",
    [
        ("text/html", BLOCKED, AccessBlockedError),
        ("application/octet-stream", BLOCKED, AccessBlockedError),
        ("text/html", b"<html>error</html>", UnexpectedContentError),
        ("application/zip", b"", UnexpectedContentError),
    ],
)
def test_bad_download_leaves_no_file(server, tmp_path, content_type, body, error):
    server.routes["/a.zip"] = (200, {"Content-Type": content_type}, body)
    with pytest.raises(error):
        HttpClient().download(server.base + "/a.zip", tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_download_keeps_bytes_and_does_not_overwrite(server, tmp_path):
    server.routes["/a.7z"] = (200, {}, SEVEN_ZIP)
    (tmp_path / "a.7z").write_bytes(b"old")
    path = HttpClient().download(server.base + "/a.7z", tmp_path)
    assert path == str(tmp_path / "a_1.7z")
    assert (tmp_path / "a_1.7z").read_bytes() == SEVEN_ZIP
    assert (tmp_path / "a.7z").read_bytes() == b"old"


@pytest.mark.parametrize(
    "headers, body, error",
    [
        ({"Content-Length": "1000000"}, b"x" * 10, requests.RequestException),
        ({}, SEVEN_ZIP, Cancelled),
    ],
)
def test_interrupted_download_is_removed(server, tmp_path, headers, body, error):
    server.routes["/a.7z"] = (200, {"Content-Length": str(len(body)), **headers}, body)

    def progress(_):
        if error is Cancelled:
            raise Cancelled

    with pytest.raises(error):
        HttpClient().download(server.base + "/a.7z", tmp_path, progress)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "platform_class, url_attribute",
    [(PSXPlatform, "catalog_url"), (GenesisPlatform, "root_url")],
)
def test_empty_catalog_is_an_error(server, platform_class, url_attribute):
    server.routes["/cat"] = (200, {}, b"<html><body></body></html>")
    platform = platform_class()
    setattr(platform, url_attribute, server.base + "/cat")
    with pytest.raises(UnexpectedContentError):
        platform.get_games()
