from app.config import Settings


def test_neon_default_scheme_is_rewritten_to_psycopg3():
    s = Settings(database_url="postgresql://user:pw@ep-x-pooler.neon.tech/db?sslmode=require")
    assert s.database_url == "postgresql+psycopg://user:pw@ep-x-pooler.neon.tech/db?sslmode=require"


def test_postgres_short_scheme_is_rewritten():
    assert Settings(database_url="postgres://u:p@h/db").database_url == "postgresql+psycopg://u:p@h/db"


def test_already_correct_scheme_is_unchanged():
    url = "postgresql+psycopg://u:p@h/db?sslmode=require"
    assert Settings(database_url=url).database_url == url


def test_sqlite_untouched():
    assert Settings(database_url="sqlite:///./dev.db").database_url == "sqlite:///./dev.db"
