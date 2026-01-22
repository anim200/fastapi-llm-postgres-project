import os
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


def _get_database_url() -> Optional[str]:
    # Prefer explicit env var, otherwise match docker-compose exposed port.
    url = os.getenv("DATABASE_URL")
    if url:
        return url
    return "postgresql://postgres:postgres@localhost:5434/practice_db"


def get_connection():
    """Return a PostgreSQL connection.

    If you started the DB via docker-compose.yml, it is available on localhost:5434.
    """

    import psycopg2

    return psycopg2.connect(_get_database_url())
