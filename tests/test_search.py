import pytest

from kummerkasten.ingest import ingest
from kummerkasten.search import read_page, search


@pytest.mark.parametrize(
    ("question", "lang", "page"),
    [
        ("Wie bekomme ich eine gelöschte Datei zurück?", "de", "files/deleted_file_management"),
        ("I lost my phone with the 2FA codes", "en", "user_2fa"),
    ],
)
def test_finds_the_right_page(pool, question, lang, page):
    found = search(pool, question, lang)
    assert len(found) == 5
    assert found[0].page == page
    assert all(p.id.startswith(f"{lang}:") for p in found)


@pytest.mark.parametrize("mode", ["keyword", "vector", "hybrid", "rerank"])
@pytest.mark.parametrize("question", ["'; DROP TABLE passages; --", "& | ! ()", "🍄"])
def test_odd_input_does_not_break_search(pool, question, mode):
    search(pool, question, "de", mode=mode)


def test_corpus_is_loaded_only_once(pool):
    assert ingest(pool) == 0


def test_read_page_keeps_the_order_of_the_manual(pool):
    passages = read_page(pool, "files/quota", "en")
    assert [p.anchor for p in passages] == [
        "storage-quota",
        "storage-quota",
        "deleted-files-and-the-trash-bin",
    ]
    assert read_page(pool, "nope", "en") == []
