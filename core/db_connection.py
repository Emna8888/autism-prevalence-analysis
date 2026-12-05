
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def get_engine():
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    database = os.getenv("DB_NAME", "autism_dw")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")

    if not user or not password:
        raise ValueError(
            "DB_USER ou DB_PASSWORD manquant dans le fichier .env"
        )

    connection_url = (
        f"postgresql+psycopg2://{user}:{password}"
        f"@{host}:{port}/{database}"
    )

    return create_engine(connection_url, pool_pre_ping=True)


def test_connection():
    engine = get_engine()

    with engine.connect() as connection:
        return connection.execute(
            text("SELECT current_database()")
        ).scalar_one()
