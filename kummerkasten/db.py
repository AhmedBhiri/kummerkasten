from pgvector.psycopg import register_vector
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import settings
from .embed import DIMENSIONS

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS passages (
    id        text PRIMARY KEY,
    position  integer NOT NULL,
    lang      text NOT NULL,
    page      text NOT NULL,
    anchor    text NOT NULL,
    title     text NOT NULL,
    heading   text NOT NULL,
    text      text NOT NULL,
    url       text NOT NULL,
    embedding vector({DIMENSIONS}) NOT NULL,
    words     tsvector NOT NULL
);
CREATE INDEX IF NOT EXISTS passages_words ON passages USING gin (words);
CREATE TABLE IF NOT EXISTS corpus_version (hash text NOT NULL);
"""


def open_pool() -> ConnectionPool:
    pool = ConnectionPool(
        settings.database_url,
        min_size=1,
        max_size=8,
        kwargs={"row_factory": dict_row},
        configure=_configure,
        open=False,
    )
    pool.open(wait=True, timeout=30)
    return pool


def _configure(connection) -> None:
    connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
    connection.commit()
    register_vector(connection)
