"""Load data/corpus.jsonl into PostgreSQL. Does nothing when the same corpus is already there."""

import hashlib
import json

from psycopg_pool import ConnectionPool

from . import embed
from .config import settings
from .db import SCHEMA, open_pool

TEXT_SEARCH = {"de": "german", "en": "english"}


def as_document(row: dict) -> str:
    """What the models read: the passage with its page title and heading, which often name the topic."""
    return f"{row['title']} > {row['heading']}\n{row['text']}"


def ingest(pool: ConnectionPool) -> int:
    raw = settings.corpus.read_bytes()
    version = hashlib.sha256(raw + embed.REVISION.encode()).hexdigest()
    with pool.connection() as db:
        # Two servers starting together would otherwise both try to load the corpus.
        db.execute("SELECT pg_advisory_xact_lock(71)")
        db.execute(SCHEMA)
        if db.execute("SELECT 1 FROM corpus_version WHERE hash = %s", [version]).fetchone():
            return 0
        rows = [json.loads(line) for line in raw.decode().splitlines()]
        vectors = embed.embed_passages([as_document(r) for r in rows])
        db.execute("TRUNCATE passages, corpus_version")
        with db.cursor() as cursor:
            cursor.executemany(
                """INSERT INTO passages VALUES (
                    %(id)s, %(position)s, %(lang)s, %(page)s, %(anchor)s, %(title)s, %(heading)s, %(text)s,
                    %(url)s, %(embedding)s,
                    setweight(to_tsvector(%(config)s::regconfig, %(title)s || ' ' || %(heading)s), 'A')
                    || to_tsvector(%(config)s::regconfig, %(text)s))""",
                [
                    r | {"position": i, "embedding": v, "config": TEXT_SEARCH[r["lang"]]}
                    for i, (r, v) in enumerate(zip(rows, vectors, strict=True))
                ],
            )
        db.execute("INSERT INTO corpus_version VALUES (%s)", [version])
    return len(rows)


if __name__ == "__main__":
    with open_pool() as pool:
        print(f"{ingest(pool)} passages loaded")
