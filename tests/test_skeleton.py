"""Verify the documented interfaces used by other modules."""

import importlib
import subprocess
import sys
from inspect import signature
from pathlib import Path

import pytest

import main
from assistant import (
    cli,
    contact_commands,
    note_commands,
    storage,
    suggestions,
    ui,
)
from assistant.contacts import (
    Address,
    AddressBook,
    Birthday,
    Contact,
    Email,
    Field,
    Name,
    Phone,
)
from assistant.notes import Note, NoteBook

ROOT = Path(main.__file__).resolve().parent


@pytest.mark.parametrize(
    "module",
    [
        "assistant",
        "assistant.contacts",
        "assistant.contact_commands",
        "assistant.notes",
        "assistant.note_commands",
        "assistant.storage",
        "assistant.suggestions",
        "assistant.cli",
        "assistant.ui",
        "main",
    ],
)
def test_imports(module):
    assert importlib.import_module(module).__name__ == module


@pytest.mark.parametrize("field", [Name, Address, Phone, Email, Birthday])
def test_contact_field_inheritance(field):
    assert issubclass(field, Field)


def test_save_error_is_an_os_error():
    assert issubclass(storage.SaveError, OSError)


def public_signature(callable_object, *, skip_receiver=False):
    actual = signature(callable_object)
    parameters = list(actual.parameters.values())
    if skip_receiver:
        parameters = parameters[1:]
    return str(
        actual.replace(
            parameters=[
                param.replace(annotation=param.empty) for param in parameters
            ],
            return_annotation=actual.empty,
        )
    )


@pytest.mark.parametrize(
    ("method", "expected"),
    [
        (Contact.to_dict, "()"),
        (
            AddressBook.add_contact,
            "(name, *, address=None, phone=None, email=None, birthday=None)",
        ),
        (AddressBook.get_contact, "(name)"),
        (AddressBook.list_contacts, "()"),
        (AddressBook.update_contact, "(name, /, **changes)"),
        (AddressBook.delete_contact, "(name)"),
        (AddressBook.search_contacts, "(query, *, field='name')"),
        (
            AddressBook.upcoming_birthdays,
            "(days, *, today=None, exact=False)",
        ),
        (AddressBook.to_dict, "()"),
        (Note.to_dict, "()"),
        (NoteBook.add_note, "(text)"),
        (NoteBook.get_note, "(note_id)"),
        (NoteBook.list_notes, "()"),
        (NoteBook.update_note, "(note_id, text)"),
        (NoteBook.delete_note, "(note_id)"),
        (NoteBook.search_notes, "(query)"),
        (NoteBook.add_tags, "(note_id, tags)"),
        (NoteBook.find_by_tag, "(tag)"),
        (NoteBook.sort_by_tags, "(tags)"),
        (NoteBook.to_dict, "()"),
    ],
)
def test_public_instance_method_signature(method, expected):
    assert public_signature(method, skip_receiver=True) == expected


@pytest.mark.parametrize(
    ("callable_object", "expected"),
    [
        (Field, "(value)"),
        (Contact.from_dict, "(data)"),
        (AddressBook.from_dict, "(data)"),
        (Note.from_dict, "(data)"),
        (NoteBook.from_dict, "(data)"),
        (storage.load_data, "(path)"),
        (storage.save_data, "(data, path)"),
        (ui.prompt, "(label)"),
        (ui.info, "(message)"),
        (ui.success, "(message)"),
        (ui.error, "(message)"),
        (ui.show_contacts, "(contacts)"),
        (ui.show_notes, "(notes)"),
        (ui.show_birthdays, "(items, *, today=None)"),
        (contact_commands.get_handlers, "(book, on_change)"),
        (note_commands.get_handlers, "(notes, on_change)"),
        (suggestions.suggest_command, "(text, commands)"),
        (cli.run, "(book, notes, on_change, *, has_unsaved_changes)"),
    ],
)
def test_public_signature(callable_object, expected):
    assert public_signature(callable_object) == expected


@pytest.mark.parametrize(
    ("factory", "book_type", "commands"),
    [
        (
            contact_commands.get_handlers,
            AddressBook,
            {
                "add-contact",
                "list-contacts",
                "edit-contact",
                "delete-contact",
                "find-contact",
                "birthdays",
            },
        ),
        (
            note_commands.get_handlers,
            NoteBook,
            {
                "add-note",
                "list-notes",
                "edit-note",
                "delete-note",
                "find-note",
                "add-tag",
                "find-tag",
                "sort-notes",
            },
        ),
    ],
)
def test_factories_register_callable_commands(factory, book_type, commands):
    handlers = factory(book_type(), lambda: None)
    assert commands <= handlers.keys()
    for name in commands:
        signature(handlers[name]).bind()


def test_registry_dispatches_handlers_from_both_factories(monkeypatch):
    called = []
    entries = iter(["contact-command", "note-command", "exit"])
    monkeypatch.setattr(
        contact_commands,
        "get_handlers",
        lambda book, on_change: {
            "contact-command": lambda: called.append("A")
        },
    )
    monkeypatch.setattr(
        note_commands,
        "get_handlers",
        lambda notes, on_change: {"note-command": lambda: called.append("B")},
    )
    monkeypatch.setattr("builtins.input", lambda label: next(entries))
    cli.run(
        AddressBook(),
        NoteBook(),
        lambda: pytest.fail("Unexpected save"),
        has_unsaved_changes=lambda: False,
    )
    assert called == ["A", "B"]


def run_main(home, commands):
    return subprocess.run(
        [sys.executable, str(ROOT / "main.py")],
        cwd=home,
        env={"HOME": str(home), "USERPROFILE": str(home)},
        input=commands,
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )


@pytest.mark.parametrize("exit_command", ["exit\n", "close\n", ""])
def test_cli_starts_and_exits(tmp_path, exit_command):
    result = run_main(tmp_path, exit_command)
    assert "help" in result.stdout.lower()
    assert result.stderr == ""


def test_cli_recovers_after_blank_and_unknown_input(tmp_path):
    result = run_main(tmp_path, "\nno-such-command\nhelp\nexit\n")
    output = result.stdout.lower()
    assert "unknown" in output
    assert output.count("help") >= 2


def test_cli_interrupt_exits_without_saving(monkeypatch):
    def interrupt(label):
        raise KeyboardInterrupt

    monkeypatch.setattr("builtins.input", interrupt)
    cli.run(
        AddressBook(),
        NoteBook(),
        lambda: pytest.fail("Unexpected save"),
        has_unsaved_changes=lambda: False,
    )


def test_read_only_cli_leaves_existing_data_intact(tmp_path):
    path = tmp_path / ".personal_assistant" / "data.json"
    path.parent.mkdir()
    payload = b'{ "schema_version": 1, "contacts": [], "notes": [] }\n'
    path.write_bytes(payload)
    timestamp = path.stat().st_mtime_ns

    run_main(tmp_path, "help\nexit\n")

    assert path.read_bytes() == payload
    assert path.stat().st_mtime_ns == timestamp


def test_main_callbacks_wrap_failure_and_clear_dirty_after_retry(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    path = tmp_path / ".personal_assistant" / "data.json"
    saves = []
    failure = OSError("Synthetic write failure")

    def save_data(data, path):
        saves.append((data, path))
        if len(saves) == 1:
            raise failure

    def run(book, notes, on_change, *, has_unsaved_changes):
        assert not has_unsaved_changes()
        with pytest.raises(storage.SaveError) as caught:
            on_change()
        assert caught.value.__cause__ is failure
        assert has_unsaved_changes()
        assert on_change() is None
        assert not has_unsaved_changes()

    monkeypatch.setattr(storage, "save_data", save_data)
    monkeypatch.setattr(cli, "run", run)
    main.main()
    expected = {"schema_version": 1, "contacts": [], "notes": []}
    assert saves == [(expected, path), (expected, path)]
