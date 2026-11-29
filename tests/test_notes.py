import pytest

from assistant.notes import Note, NoteBook


def test_note_crud_and_persistence():
    book = NoteBook()
    note = book.add_note("  Купити  каву  ")
    assert note.id
    assert note.text == "Купити  каву"
    assert note.tags == []
    assert book.get_note(note.id) is note
    assert book.list_notes() == [note]

    book.add_tags(note.id, ["Home"])
    updated = book.update_note(note.id, "  Buy  oat milk  ")
    assert updated.id == note.id
    assert updated.text == "Buy  oat milk"
    assert updated.tags == ["home"]

    restored = NoteBook.from_dict(book.to_dict())
    assert len(restored.list_notes()) == 1
    assert restored.to_dict() == book.to_dict()

    book.delete_note(note.id)
    assert book.list_notes() == []
    with pytest.raises(ValueError):
        book.get_note(note.id)


def test_search_text_and_tags():
    book = NoteBook()
    n1 = book.add_note("Python sprint notes")
    n2 = book.add_note("Groceries list")
    n3 = book.add_note("Python architecture draft")

    book.add_tags(n1.id, ["Work", "python", "work"])
    book.add_tags(n2.id, ["Home"])
    book.add_tags(n3.id, ["python", "design"])

    assert book.get_note(n1.id).tags == ["work", "python"]
    assert book.search_notes("  PYTHON  ") == [n1, n3]
    assert book.search_notes("work") == []
    assert book.find_by_tag(" WORK ") == [n1]
    assert book.find_by_tag("wor") == []


def test_sort_by_tags_by_match_count_then_book_order():
    book = NoteBook()
    work = book.add_note("Work")
    home = book.add_note("Home")
    both = book.add_note("Work and urgent")
    urgent = book.add_note("Urgent")
    untagged = book.add_note("Untagged")
    book.add_tags(work.id, ["work"])
    book.add_tags(home.id, ["home"])
    book.add_tags(both.id, ["work", "urgent"])
    book.add_tags(urgent.id, ["urgent"])
    original = book.to_dict()

    assert book.sort_by_tags([" Urgent ", "WORK", "urgent"]) == [
        both,
        work,
        urgent,
        home,
        untagged,
    ]
    assert book.sort_by_tags(["missing"]) == book.list_notes()
    assert book.to_dict() == original


def test_load_notes_normalizes_tags_and_preserves_legacy_text():
    book = NoteBook.from_dict(
        [
            {
                "id": "a",
                "text": "  Старі  нотатки  ",
                "tags": [" Work ", "WORK", " Straße "],
            },
            {"id": "b", "text": "No tags"},
        ]
    )

    assert book.to_dict() == [
        {"id": "a", "text": "  Старі  нотатки  ", "tags": ["work", "strasse"]},
        {"id": "b", "text": "No tags", "tags": []},
    ]


@pytest.mark.parametrize(
    ("records", "message"),
    [
        ([{"id": "a", "text": " \t "}], "Note text cannot be empty"),
        (
            [{"id": "a", "text": "Note", "tags": ["Work", " "]}],
            "Tag cannot be empty",
        ),
        (
            [{"id": "a", "text": "First"}, {"id": "a", "text": "Second"}],
            "Duplicate note ID",
        ),
    ],
)
def test_load_notes_rejects_invalid_records(records, message):
    with pytest.raises(ValueError, match=message):
        NoteBook.from_dict(records)


def test_invalid_inputs_raise_value_error():
    book = NoteBook()
    with pytest.raises(ValueError):
        book.add_note("   ")
    with pytest.raises(ValueError):
        book.search_notes("")
    with pytest.raises(ValueError):
        book.find_by_tag("  ")
    note = book.add_note("Sample")
    with pytest.raises(ValueError):
        book.add_tags(note.id, ["ok", ""])
    with pytest.raises(ValueError):
        book.add_tags("unknown", ["work"])
    with pytest.raises(ValueError):
        book.sort_by_tags([])
    with pytest.raises(ValueError):
        Note.from_dict({"id": "", "text": "x", "tags": []})
