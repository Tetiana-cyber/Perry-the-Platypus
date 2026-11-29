from unittest.mock import Mock

import pytest

from assistant import ui
from assistant.note_commands import get_handlers
from assistant.notes import NoteBook
from assistant.storage import SaveError


@pytest.mark.parametrize(
    ("command", "has_notes", "message"),
    [
        ("list-notes", False, "No notes yet."),
        ("find-note", True, "No matching notes found."),
        ("find-tag", True, "No matching notes found."),
        ("sort-notes", False, "No notes yet."),
    ],
)
def test_show_empty_results_as_info(monkeypatch, command, has_notes, message):
    book = NoteBook()
    if has_notes:
        book.add_note("Example")
    save, info, show = Mock(), Mock(), Mock()
    monkeypatch.setattr(ui, "prompt", Mock(return_value="work"))
    monkeypatch.setattr(ui, "info", info)
    monkeypatch.setattr(ui, "show_notes", show)

    get_handlers(book, save)[command]()

    info.assert_called_once_with(message)
    show.assert_not_called()
    save.assert_not_called()


@pytest.mark.parametrize(
    "command", ["list-notes", "find-note", "find-tag", "sort-notes"]
)
def test_read_only_commands_show_matching_notes(monkeypatch, command):
    book = NoteBook()
    note = book.add_note("Work example")
    book.add_tags(note.id, ["work"])
    save, show = Mock(), Mock()
    monkeypatch.setattr(ui, "prompt", Mock(return_value=" WORK "))
    monkeypatch.setattr(ui, "show_notes", show)

    get_handlers(book, save)[command]()

    show.assert_called_once_with([note])
    save.assert_not_called()


@pytest.mark.parametrize("command", ["add-tag", "sort-notes"])
def test_reject_empty_comma_separated_tags(monkeypatch, command):
    book = NoteBook()
    note = book.add_note("Example")
    inputs = (
        [note.id, "work,,urgent"] if command == "add-tag" else ["work,,urgent"]
    )
    save = Mock()
    monkeypatch.setattr(ui, "prompt", Mock(side_effect=inputs))

    with pytest.raises(ValueError, match="Tag cannot be empty"):
        get_handlers(book, save)[command]()

    assert note.tags == []
    save.assert_not_called()


@pytest.mark.parametrize("command", ["add-tag", "edit-note", "delete-note"])
def test_unchanged_note_does_not_trigger_save(monkeypatch, command, capsys):
    book = NoteBook()
    note = book.add_note("Example")
    book.add_tags(note.id, ["work"])
    value, message = {
        "add-tag": (" WORK ", "No new tags to add."),
        "edit-note": (" Example ", "No changes to save."),
        "delete-note": ("n", "Deletion cancelled."),
    }[command]
    save = Mock()
    before = book.to_dict()
    monkeypatch.setattr(ui, "prompt", Mock(side_effect=[note.id, value]))

    get_handlers(book, save)[command]()

    assert book.to_dict() == before
    assert capsys.readouterr().out == f"{message}\n"
    save.assert_not_called()


def test_add_tag_saves_before_announcing_success(monkeypatch, capsys):
    book = NoteBook()
    note = book.add_note("Example")
    save = Mock(side_effect=SaveError("Save failed"))
    monkeypatch.setattr(
        ui, "prompt", Mock(side_effect=[note.id, " Work, Терміново "])
    )

    with pytest.raises(SaveError, match="Save failed"):
        get_handlers(book, save)["add-tag"]()

    assert note.tags == ["work", "терміново"]
    save.assert_called_once_with()
    assert capsys.readouterr().out == ""
