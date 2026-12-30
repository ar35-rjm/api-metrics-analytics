from sqlalchemy.engine import make_url

from src.config import Settings


def test_database_url_survives_special_characters_in_password():
    url = Settings(DB_PASSWORD="p@ss/w:rd", DB_HOST="db.local").DATABASE_URL

    parsed = make_url(url.render_as_string(hide_password=False))

    assert parsed.host == "db.local"
    assert parsed.password == "p@ss/w:rd"


def test_database_url_uses_the_installed_driver():
    assert Settings().DATABASE_URL.get_driver_name() == "psycopg2"
