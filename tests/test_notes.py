import pytest

from assistant.notes import Note, NoteBook


def test_note_crud_and_persistence():
    book = NoteBook()
    note = book.add_note("Buy milk and coffee")
    assert note.id
    assert note.text == "Buy milk and coffee"
    assert note.tags == []
    assert book.get_note(note.id) is note
    assert book.list_notes() == [note]

    updated = book.update_note(note.id, "Buy oat milk")
    assert updated.text == "Buy oat milk"

    restored = NoteBook.from_dict(book.to_dict())
    assert len(restored.list_notes()) == 1
    assert restored.get_note(note.id).text == "Buy oat milk"

    book.delete_note(note.id)
    assert book.list_notes() == []
    with pytest.raises(ValueError):
        book.get_note(note.id)


def test_search_tags_and_sort_by_tags():
    book = NoteBook()
    n1 = book.add_note("Python sprint notes")
    n2 = book.add_note("Groceries list")
    n3 = book.add_note("Python architecture draft")

    book.add_tags(n1.id, ["Work", "python", "work"])
    book.add_tags(n2.id, ["Home"])
    book.add_tags(n3.id, ["python", "design"])

    assert book.get_note(n1.id).tags == ["work", "python"]
    assert [n.id for n in book.search_notes("PYTHON")] == [n1.id, n3.id]
    assert [n.id for n in book.find_by_tag("WORK")] == [n1.id]

    ordered = book.sort_by_tags(["home", "python"])
    assert ordered[0].id == n2.id
    assert {n.id for n in ordered[1:]} == {n1.id, n3.id}
    assert [n.id for n in ordered[1:]] == sorted([n1.id, n3.id])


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
        Note.from_dict({"id": "", "text": "x", "tags": []})
