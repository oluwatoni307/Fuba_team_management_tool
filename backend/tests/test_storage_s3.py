"""The S3-compatible store (Supabase, R2, S3). Signing is offline, so no network is needed."""

from urllib.parse import parse_qs, urlparse

import pytest

from app.storage import S3Storage


@pytest.fixture
def store(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIDEXAMPLE")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "secret")
    return S3Storage("files", "https://abc.storage.supabase.co/storage/v1/s3", "eu-west-1")


def test_upload_link_is_a_signed_put_with_a_short_life(store):
    t = store.upload_target("occ/1/abc", 1024)
    u = urlparse(t["url"])
    assert t["method"] == "PUT" and "fields" not in t
    assert u.netloc == "abc.storage.supabase.co" and u.path == "/storage/v1/s3/files/occ/1/abc"
    q = parse_qs(u.query)
    assert q["X-Amz-Algorithm"] == ["AWS4-HMAC-SHA256"] and q["X-Amz-Expires"] == ["900"]
    assert "eu-west-1" in q["X-Amz-Credential"][0]


def test_download_is_forced_to_save_unless_a_safe_image_or_video(store):
    risky = parse_qs(urlparse(store.download_url("k", "a.html", "text/html", inline=True)).query)
    assert risky["response-content-disposition"][0].startswith("attachment")
    assert risky["response-content-type"] == ["application/octet-stream"]
    safe = parse_qs(urlparse(store.download_url("k", "a.png", "image/png", inline=True)).query)
    assert safe["response-content-disposition"][0].startswith("inline")
    assert safe["X-Amz-Expires"] == ["300"]
