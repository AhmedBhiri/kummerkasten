"""Find the passages that answer a question.

The app uses "rerank": the 20 closest passages by meaning, put in order by a second model that
reads question and passage together. The other modes are kept so that evals/run_search.py can
show what each step is worth. See docs/decisions.md.
"""

from typing import Literal

from psycopg_pool import ConnectionPool
from pydantic import BaseModel

from .embed import embed_question
from .ingest import TEXT_SEARCH, as_document
from .rerank import rerank

Language = Literal["de", "en"]
Mode = Literal["keyword", "vector", "hybrid", "rerank"]

CANDIDATES = 20
RRF_K = 60  # Usual constant for reciprocal rank fusion. Higher means the top ranks count for less.


class Passage(BaseModel):
    id: str
    page: str
    anchor: str
    title: str
    heading: str
    text: str
    url: str


FIELDS = "id, page, anchor, title, heading, text, url"

# 1133 rows are scanned in about a millisecond, so there is no approximate vector index.
VECTOR = f"SELECT {FIELDS} FROM passages WHERE lang = %(lang)s ORDER BY embedding <=> %(vector)s LIMIT %(n)s"

# plainto_tsquery wants every word to match. A whole question never would, so the words are joined with OR.
KEYWORD = f"""
WITH q AS (
    SELECT replace(plainto_tsquery(%(config)s::regconfig, %(question)s)::text, '&', '|')::tsquery AS query
)
SELECT {FIELDS} FROM passages, q WHERE lang = %(lang)s AND words @@ q.query
ORDER BY ts_rank_cd(words, q.query, 1) DESC, id LIMIT %(n)s
"""


def merge(rankings: list[list[str]]) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, key in enumerate(ranking, start=1):
            scores[key] = scores.get(key, 0) + 1 / (RRF_K + rank)
    return sorted(scores, key=lambda key: (-scores[key], key))


def search(
    pool: ConnectionPool, question: str, lang: Language, limit: int = 5, mode: Mode = "rerank"
) -> list[Passage]:
    values = {"question": question, "lang": lang, "config": TEXT_SEARCH[lang], "n": CANDIDATES}
    if mode != "keyword":
        values["vector"] = embed_question(question)
    queries = {"hybrid": [VECTOR, KEYWORD], "vector": [VECTOR], "rerank": [VECTOR], "keyword": [KEYWORD]}[
        mode
    ]
    with pool.connection() as db:
        results = [db.execute(query, values).fetchall() for query in queries]
    found = {row["id"]: row for rows in results for row in rows}
    order = merge([[row["id"] for row in rows] for rows in results])
    if mode == "rerank":
        order = rerank(question, {key: as_document(found[key]) for key in order})
    return [Passage(**found[key]) for key in order[:limit]]


def read_page(pool: ConnectionPool, page: str, lang: Language) -> list[Passage]:
    with pool.connection() as db:
        rows = db.execute(
            f"SELECT {FIELDS} FROM passages WHERE page = %s AND lang = %s ORDER BY position", [page, lang]
        ).fetchall()
    return [Passage(**row) for row in rows]
