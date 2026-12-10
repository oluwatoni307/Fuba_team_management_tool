"""Production must be safe by default."""

import pytest

from app.config import get_settings


@pytest.fixture(autouse=True)
def fresh_settings():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_production_refuses_the_development_secret(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError):
        get_settings()


def test_production_cookies_are_secure_unless_turned_off(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
    monkeypatch.delenv("COOKIE_SECURE", raising=False)
    assert get_settings().cookie_secure is True


def test_development_cookies_work_over_plain_http(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("COOKIE_SECURE", raising=False)
    assert get_settings().cookie_secure is False


def test_database_addresses_from_hosts_are_fixed_for_our_driver():
    from app.config import clean_database_url

    assert clean_database_url("postgres://u:p@h:6543/db") == "postgresql+psycopg://u:p@h:6543/db"
    assert clean_database_url("postgresql://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert clean_database_url("postgresql+psycopg://u@h/db") == "postgresql+psycopg://u@h/db"


def test_on_vercel_there_is_no_loop_and_catch_up_on_open_is_on(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("SCHEDULER_ENABLED", raising=False)
    monkeypatch.delenv("LAZY_SCHEDULE", raising=False)
    s = get_settings()
    assert s.serverless and not s.scheduler_enabled and s.lazy_schedule
