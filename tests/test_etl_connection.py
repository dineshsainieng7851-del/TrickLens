import pytest

from etl import etl_pipeline as etl


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("postgres://u:p@h/db", "postgresql+psycopg2://u:p@h/db"),
        ("postgresql://u:p@h/db?sslmode=require", "postgresql+psycopg2://u:p@h/db?sslmode=require"),
        ("postgresql+psycopg2://u:p@h/db", "postgresql+psycopg2://u:p@h/db"),
        ("  postgresql://u:p@h/db \n", "postgresql+psycopg2://u:p@h/db"),
    ],
)
def test_normalise_url(raw, expected):
    assert etl._normalise_url(raw) == expected


def test_redact_url_hides_password():
    red = etl.redact_url("postgresql://alice:s3cret@host:5432/tricklens")
    assert "s3cret" not in red
    assert "alice:****@host" in red


def test_get_engine_missing_env_raises(monkeypatch):
    monkeypatch.setattr(etl, "load_env", lambda: False)
    monkeypatch.delenv("TRICKLENS_TEST_URL", raising=False)
    with pytest.raises(etl.MissingDatabaseURL):
        etl.get_engine("TRICKLENS_TEST_URL")


def test_get_engine_builds_psycopg2_engine(monkeypatch):
    monkeypatch.setattr(etl, "load_env", lambda: False)
    monkeypatch.setenv("TRICKLENS_TEST_URL", "postgres://u:p@localhost:5432/tricklens")
    engine = etl.get_engine("TRICKLENS_TEST_URL")  # no connection is made here
    assert engine.url.drivername == "postgresql+psycopg2"
    assert engine.url.database == "tricklens"
