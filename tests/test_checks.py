import pytest

from kummerkasten.assistant import Draft, find_problem, numbers_in
from kummerkasten.search import Passage, merge

PASSAGE = Passage(
    id="en:trash:0", page="trash", anchor="time", title="Deleted files", heading="Retention",
    text="By default, deleted files are retained for at least 30 days.", url="https://example.com",
)  # fmt: skip


def problem(answer: str, sources: list[int], question: str = "How long?") -> str:
    return find_problem(question, Draft(answered=True, answer=answer, sources=sources), [PASSAGE])


def test_good_answer_passes():
    assert problem("They stay for 30 days.", [1]) == ""


def test_invented_number_is_caught():
    assert "90" in problem("They stay for 90 days.", [1])


def test_number_from_the_question_is_fine():
    assert problem("Yes, after 30 days they can go, so 5 GB may be freed.", [1], "Will 5 GB be freed?") == ""


def test_answer_needs_a_real_source():
    assert "sources" in problem("They stay for 30 days.", [])
    assert "sources" in problem("They stay for 30 days.", [2])
    assert "sources" in problem("They stay for 30 days.", [0])


def test_empty_answer_is_caught():
    assert problem("  ", [1])


def test_answer_that_breaks_off_is_caught():
    assert "breaks off" in problem("Open the window „Free/Busy", [1])


@pytest.mark.parametrize(
    "answer",
    [
        "1. Open the settings\n2. Click **Security**\n3. Create a new app password",
        "Do this:\n- Open the trash bin\n- Select the file\n- Click Restore",
        "1. Öffnen Sie die Einstellungen\n2. Klicken Sie auf „Sicherheit“\n3. Melden Sie sich wieder an",
        "So geht es:\n\n* Papierkorb öffnen\n* Datei auswählen\n* Auf „Wiederherstellen“ (rechts) klicken",
    ],
)
def test_finished_list_needs_no_full_stop(answer):
    assert problem(answer, [1]) == ""


@pytest.mark.parametrize(
    "answer",
    [
        # The last item has an open quotation mark, bold name or bracket.
        "1. Open the calendar\n2. Open the window „Free/Busy",
        "1. Kalender öffnen\n2. Klicken Sie auf „Verfügbarkeit",
        "1. Open the settings\n2. Click **Secur",
        "- Papierkorb öffnen\n- Datei auswählen (rechts",
        # It ends in a word that needs another one.
        "1. Open the settings\n2. Click on the",
        "1. Einstellungen öffnen\n2. Wählen Sie die Datei und",
        # The other items end in a full stop, this one doesn't.
        "1. Open the settings.\n2. Click Secur",
        "1. Öffnen Sie die Einstellungen.\n2. Klicken Sie auf Sicherh",
        # There is nothing after the marker, or only one item to go by.
        "1. Open the settings\n2.",
        "- Papierkorb öffnen\n- ",
        "1. Open the sett",
        # The list is finished, the sentence after it is not.
        "- Papierkorb öffnen\n- Datei auswählen\nDanach können Sie",
    ],
)
def test_list_that_breaks_off_is_caught(answer):
    assert "breaks off" in problem(answer, [1])


def test_not_knowing_is_never_a_problem():
    assert find_problem("?", Draft(answered=False, answer="", sources=[]), [PASSAGE]) == ""


def test_list_markers_are_not_facts():
    assert numbers_in("1. Open settings\n2. Wait 10 minutes") == {"10"}


def test_merge_prefers_what_both_lists_found():
    assert merge([["a", "b"], ["b", "c"]])[0] == "b"
