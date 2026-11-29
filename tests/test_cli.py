"""Exercise the CLI, shared formatters, and save recovery."""

from datetime import date
from os import terminal_size
from pathlib import Path
from unittest.mock import Mock

import pytest

import main
from assistant import cli, contact_commands, note_commands, storage, ui
from assistant.contacts import AddressBook, Contact
from assistant.notes import Note, NoteBook


def enter(monkeypatch, *entries):
    """Supply scripted input and record the prompts shown."""
    responses = iter(entries)
    prompts = []

    def read(label):
        prompts.append(label)
        response = next(responses)
        if isinstance(response, BaseException):
            raise response
        return response

    monkeypatch.setattr("builtins.input", read)
    return prompts


@pytest.mark.parametrize("exit_command", ["  ExIt ", " CLOSE "])
def test_menu_dispatch_and_input_recovery(monkeypatch, capsys, exit_command):
    def invalid_contact():
        raise ValueError("Invalid contact field.")

    fields = {}

    def read_note():
        fields["name"] = ui.prompt("Name: ")
        fields["text"] = ui.prompt("Text: ")

    monkeypatch.setattr(
        contact_commands,
        "get_handlers",
        lambda book, on_change: {"add-contact": invalid_contact},
    )
    monkeypatch.setattr(
        note_commands,
        "get_handlers",
        lambda notes, on_change: {"add-note": read_note},
    )
    prompts = enter(
        monkeypatch,
        " ",
        "add-note inline text",
        "qwertyuiop",
        "  ADD-CONTACT ",
        "  ADD-NOTE ",
        "Ada  Example",
        "  Read  the chapter  ",
        " HELP ",
        exit_command,
    )
    save = Mock()

    cli.run(AddressBook(), NoteBook(), save, has_unsaved_changes=lambda: False)

    first_menu, interaction, help_menu = capsys.readouterr().out.split(
        "Commands:"
    )
    assert first_menu == ""
    assert "  add-contact\n" in interaction
    assert "  add-note\n" in interaction
    assert "  retry-save\n" in help_menu
    assert "Enter a command or type help." in interaction
    fallback = "Error: Unknown command. Type help for available commands."
    assert interaction.count(fallback) == 2
    assert "Error: Invalid contact field." in interaction
    assert (
        prompts == ["Command: "] * 5 + ["Name: ", "Text: "] + ["Command: "] * 2
    )
    assert fields == {"name": "Ada  Example", "text": "  Read  the chapter  "}
    save.assert_not_called()


def test_startup_help_lists_all_required_commands_once(monkeypatch, capsys):
    enter(monkeypatch, "exit")
    save = Mock()

    cli.run(AddressBook(), NoteBook(), save, has_unsaved_changes=lambda: False)

    heading, *lines = capsys.readouterr().out.splitlines()
    names = [line.strip() for line in lines]
    assert heading == "Commands:"
    assert names == sorted(set(names))
    assert {
        "add-contact",
        "list-contacts",
        "edit-contact",
        "delete-contact",
        "find-contact",
        "birthdays",
        "add-note",
        "list-notes",
        "edit-note",
        "delete-note",
        "find-note",
        "help",
        "retry-save",
        "exit",
        "close",
    } <= set(names)
    save.assert_not_called()


@pytest.mark.parametrize(
    "name", ["add-contact", "help", "close", "retry-save"]
)
def test_duplicate_command_is_rejected_before_input(monkeypatch, capsys, name):
    handler = Mock()
    monkeypatch.setattr(
        note_commands, "get_handlers", lambda notes, on_change: {name: handler}
    )
    prompts = enter(monkeypatch)
    save = Mock()

    with pytest.raises(ValueError, match=f"Duplicate command name: {name}$"):
        cli.run(
            AddressBook(), NoteBook(), save, has_unsaved_changes=lambda: False
        )

    assert prompts == []
    assert capsys.readouterr().out == ""
    handler.assert_not_called()
    save.assert_not_called()


def test_contact_commands_save_only_mutations_and_restore_after_restart(
    monkeypatch, capsys, tmp_path
):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    save = Mock(wraps=storage.save_data)
    monkeypatch.setattr(storage, "save_data", save)
    enter(
        monkeypatch,
        "add-contact",
        "",  # Invalid name.
        "add-contact",
        "Contact Example",
        "",
        "invalid",
        "0123456789",
        "",
        "",
        "list-contacts",
        "find-contact",
        "phone",
        "0123",
        "birthdays",
        "0",
        "",
        "edit-contact",
        "Contact Example",
        "Updated Example",
        "",
        "",
        "",
        "",
        "delete-contact",
        "Updated Example",
        "n",
        "exit",
    )

    main.main()

    output = capsys.readouterr().out
    assert "Error: Name cannot be empty." in output
    assert "Error: Phone must contain exactly 10 digits" in output
    assert output.count("  Phone: 0123456789") == 2
    assert "No birthdays found" in output
    assert "Deletion cancelled." in output
    assert [
        [contact["name"] for contact in call.args[0]["contacts"]]
        for call in save.call_args_list
    ] == [["Contact Example"], ["Updated Example"]]

    enter(
        monkeypatch,
        "list-contacts",
        "delete-contact",
        "Updated Example",
        "y",
        "list-contacts",
        "close",
    )
    main.main()

    assert "Updated Example\n  Phone: 0123456789" in capsys.readouterr().out
    assert save.call_count == 3
    path = tmp_path / ".personal_assistant" / "data.json"
    assert storage.load_data(path)["contacts"] == []


def test_contact_save_failure_keeps_previous_file_and_retries_once(
    monkeypatch, capsys, tmp_path
):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    path = tmp_path / ".personal_assistant" / "data.json"
    save_data = storage.save_data
    save_data({"schema_version": 1, "contacts": [], "notes": []}, path)
    existing = path.read_bytes()
    replace = storage.os.replace
    attempts = []

    def fail_once(source, target):
        assert Path(target) == path
        assert path.read_bytes() == existing
        attempts.append(target)
        if len(attempts) == 1:
            raise OSError("Synthetic replace failure.")
        return replace(source, target)

    monkeypatch.setattr(storage.os, "replace", fail_once)
    enter(
        monkeypatch,
        "add-contact",
        "Contact Example",
        "",
        "",
        "",
        "",
        "list-contacts",
        "retry-save",
        "exit",
    )

    main.main()

    output = capsys.readouterr().out
    assert "Error: Save failed: Synthetic replace failure." in output
    assert "Type retry-save" in output
    assert "Contact Example\n" in output
    assert "Contact 'Contact Example' added." not in output
    assert output.count("Changes saved.") == 1
    assert len(attempts) == 2
    assert [item["name"] for item in storage.load_data(path)["contacts"]] == [
        "Contact Example"
    ]


@pytest.mark.parametrize(
    ("typo", "expected"),
    [
        ("  BRITHDAYS  ", "birthdays"),
        ("add-contct", "add-contact"),
        ("hepl", "help"),
        ("exiit", "exit"),
    ],
)
def test_unknown_command_suggests_without_dispatch(
    monkeypatch, capsys, typo, expected
):
    book, notes = AddressBook(), NoteBook()
    save = Mock()
    prompts = enter(monkeypatch, typo, "exit")

    cli.run(book, notes, save, has_unsaved_changes=lambda: False)

    output = capsys.readouterr().out
    assert f"Error: Unknown command. Did you mean '{expected}'?" in output
    assert output.count("Commands:") == 1
    assert prompts == ["Command: ", "Command: "]
    assert book.to_dict() == []
    assert notes.to_dict() == []
    save.assert_not_called()


def test_suggestions_use_registered_commands(monkeypatch, capsys):
    handler = Mock()
    monkeypatch.setattr(
        note_commands,
        "get_handlers",
        lambda notes, on_change: {"export-notes": handler},
    )
    prompts = enter(monkeypatch, "export-ntoes", "birthdays", "0", "", "exit")

    cli.run(
        AddressBook(), NoteBook(), Mock(), has_unsaved_changes=lambda: False
    )

    output = capsys.readouterr().out
    assert "Error: Unknown command. Did you mean 'export-notes'?" in output
    assert "No birthdays found for this period." in output
    assert prompts == [
        "Command: ",
        "Command: ",
        "Days from today: ",
        "Mode (exact/upcoming), Enter = exact: ",
        "Command: ",
    ]
    handler.assert_not_called()


def test_tag_commands_appear_in_startup_menu_and_help(monkeypatch, capsys):
    enter(monkeypatch, "help", "exit")

    cli.run(
        AddressBook(), NoteBook(), Mock(), has_unsaved_changes=lambda: False
    )

    startup, help_menu = capsys.readouterr().out.split("Commands:\n")[1:]
    for command in ("add-tag", "find-tag", "sort-notes"):
        assert f"  {command}" in startup.splitlines()
        assert f"  {command}" in help_menu.splitlines()


def test_cli_dispatches_registered_tag_handlers(monkeypatch):
    notes = NoteBook()
    save = Mock()
    handlers = Mock()
    registry = Mock(
        return_value={
            "add-tag": handlers.add_tag,
            "find-tag": handlers.find_tag,
            "sort-notes": handlers.sort_notes,
            "list-notes": handlers.list_notes,
        }
    )
    monkeypatch.setattr(note_commands, "get_handlers", registry)
    enter(
        monkeypatch,
        " ADD-TAG ",
        "find-tag",
        "sort-notes",
        "list-notes",
        "exit",
    )

    cli.run(AddressBook(), notes, save, has_unsaved_changes=lambda: False)

    registry.assert_called_once_with(notes, save)
    assert [call[0] for call in handlers.mock_calls] == [
        "add_tag",
        "find_tag",
        "sort_notes",
        "list_notes",
    ]
    save.assert_not_called()


@pytest.mark.parametrize("message", ["Unknown note ID.", "Tags are required."])
def test_cli_reports_tag_validation_errors(monkeypatch, capsys, message):
    add_tag = Mock(side_effect=ValueError(message))
    monkeypatch.setattr(
        note_commands, "get_handlers", lambda notes, save: {"add-tag": add_tag}
    )
    save = Mock()
    prompts = enter(monkeypatch, "add-tag", "exit")

    cli.run(AddressBook(), NoteBook(), save, has_unsaved_changes=lambda: False)

    assert f"Error: {message}" in capsys.readouterr().out.splitlines()
    assert prompts == ["Command: ", "Command: "]
    save.assert_not_called()


def test_cli_retries_failed_tag_save_without_dispatching_add_tag_again(
    monkeypatch, capsys
):
    save = Mock(side_effect=[storage.SaveError("Disk unavailable."), None])
    add_tag = Mock(side_effect=save)
    monkeypatch.setattr(
        note_commands, "get_handlers", lambda notes, save: {"add-tag": add_tag}
    )
    enter(monkeypatch, "add-tag", "retry-save", "exit")

    cli.run(
        AddressBook(),
        NoteBook(),
        save,
        has_unsaved_changes=lambda: save.call_count == 1,
    )

    output = capsys.readouterr().out
    assert "Error: Save failed: Disk unavailable." in output
    assert "Changes are still in memory. Type retry-save" in output
    assert output.count("Changes saved.") == 1
    assert save.call_count == 2
    add_tag.assert_called_once_with()


def test_retry_save_typo_does_not_save_pending_changes(monkeypatch, capsys):
    save = Mock()
    prompts = enter(monkeypatch, "retry-svae", "exit", "yes")

    cli.run(AddressBook(), NoteBook(), save, has_unsaved_changes=lambda: True)

    output = capsys.readouterr().out
    assert "Error: Unknown command. Did you mean 'retry-save'?" in output
    assert "There are unsaved changes." in output
    assert prompts == ["Command: ", "Command: ", "Exit without saving? [y/N] "]
    save.assert_not_called()


def test_retry_saves_both_books_without_repeating_mutation(
    monkeypatch, capsys, tmp_path
):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    note_records = []
    contact_records = [{"name": "Ada Example"}]
    saved_data = []

    def get_handlers(notes, on_change):
        def add():
            note_records.append({"text": ui.prompt("Text: ")})
            on_change()
            ui.success("Note added.")

        return {"add-note": add}

    def save_data(data, path):
        assert path == tmp_path / ".personal_assistant" / "data.json"
        saved_data.append(data)
        if len(saved_data) < 3:
            raise OSError("Disk unavailable.")

    monkeypatch.setattr(note_commands, "get_handlers", get_handlers)
    monkeypatch.setattr(AddressBook, "to_dict", lambda book: contact_records)
    monkeypatch.setattr(NoteBook, "to_dict", lambda notes: list(note_records))
    monkeypatch.setattr(storage, "save_data", save_data)
    prompts = enter(
        monkeypatch,
        "retry-save",
        "add-note",
        "Read chapter two",
        "exit",
        "",
        "retry-save",
        "retry-save",
        "close",
    )

    main.main()

    output = capsys.readouterr().out
    assert note_records == [{"text": "Read chapter two"}]
    expected = {
        "schema_version": 1,
        "contacts": contact_records,
        "notes": note_records,
    }
    assert saved_data == [expected] * 3
    assert output.count("Error: Save failed: Disk unavailable.") == 2
    assert "Changes are still in memory. Type retry-save" in output
    assert "Note added." not in output
    assert output.count("Changes saved.") == 1
    assert "No unsaved changes." in output
    assert prompts.count("Exit without saving? [y/N] ") == 1


@pytest.mark.parametrize(
    "exit_signal", ["exit", "close", KeyboardInterrupt(), EOFError()]
)
def test_dirty_exit_can_be_declined(monkeypatch, capsys, exit_signal):
    prompts = enter(monkeypatch, exit_signal, "n", "exit", " YES ")
    save = Mock()

    cli.run(AddressBook(), NoteBook(), save, has_unsaved_changes=lambda: True)

    assert prompts.count("Exit without saving? [y/N] ") == 2
    assert capsys.readouterr().out.count("There are unsaved changes.") == 2
    save.assert_not_called()


def test_interrupt_during_confirmation_keeps_changes(monkeypatch):
    prompts = enter(monkeypatch, "exit", KeyboardInterrupt(), "close", "y")

    cli.run(
        AddressBook(), NoteBook(), Mock(), has_unsaved_changes=lambda: True
    )

    assert prompts.count("Command: ") == 2


def test_dirty_eof_warns_if_confirmation_cannot_be_read(monkeypatch, capsys):
    enter(monkeypatch, EOFError(), EOFError())
    save = Mock()

    cli.run(AddressBook(), NoteBook(), save, has_unsaved_changes=lambda: True)

    assert (
        "Input ended. Unsaved changes will be lost." in capsys.readouterr().out
    )
    save.assert_not_called()


def test_shared_messages(capsys):
    ui.info("Nothing changed.")
    ui.success("Changes saved.")
    ui.error("Invalid input.")

    assert capsys.readouterr().out.splitlines() == [
        "Nothing changed.",
        "Changes saved.",
        "Error: Invalid input.",
    ]


@pytest.mark.parametrize(
    ("show", "message"),
    [
        (ui.show_contacts, "No contacts found."),
        (ui.show_notes, "No notes found."),
        (ui.show_birthdays, "No upcoming birthdays found."),
    ],
)
def test_empty_result_is_neutral(capsys, show, message):
    show(iter(()))

    assert capsys.readouterr().out.strip() == message


def test_contacts_show_available_fields_and_preserve_order(capsys):
    contact = Contact(
        "Ada Example",
        address="Example Street 10",
        phone="0123456789",
        email="ada@example.com",
        birthday=date(2000, 1, 2),
    )
    ui.show_contacts(iter([contact, Contact("Another Example")]))

    assert capsys.readouterr().out.splitlines() == [
        "Ada Example",
        "  Address: Example Street 10",
        "  Phone: 0123456789",
        "  Email: ada@example.com",
        "  Birthday: 02.01.2000",
        "Another Example",
    ]


def test_notes_show_id_text_and_tags(capsys):
    note = Note("First  line\nSecond line")
    note.tags.extend(["work", "study"])
    plain_note = Note("An untagged note.")

    ui.show_notes(iter([note, plain_note]))

    assert capsys.readouterr().out.splitlines() == [
        f"Note {note.id}",
        "First  line",
        "Second line",
        "  Tags: work, study",
        f"Note {plain_note.id}",
        "An untagged note.",
    ]


def test_contact_table_preserves_fields_and_order(monkeypatch, capsys):
    monkeypatch.setattr(ui.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(
        ui, "get_terminal_size", lambda: terminal_size((64, 24))
    )
    first = Contact(
        "Ada Example",
        address="Example Street 10",
        phone="0123456789",
        email="ada@example.invalid",
        birthday=date(2000, 1, 2),
    )
    ui.show_contacts(iter([first, Contact("Second Example")]))

    lines = capsys.readouterr().out.splitlines()
    assert [part.strip() for part in lines[0].split("|")] == [
        "Name",
        "Contact details",
    ]
    assert [line.split("|", 1)[1].strip() for line in lines[2:]] == [
        "Address: Example Street 10",
        "Phone: 0123456789",
        "Email: ada@example.invalid",
        "Birthday: 02.01.2000",
        "",
    ]
    assert lines[2].startswith("Ada Example")
    assert lines[-1].startswith("Second Example")


def test_note_table_wraps_long_and_wide_text(monkeypatch, capsys):
    monkeypatch.setattr(ui.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(
        ui, "get_terminal_size", lambda: terminal_size((64, 24))
    )
    note = Note(f"{'x' * 62}\n{'文' * 40}")
    note.tags.extend(["work", "навчання"])
    ui.show_notes(iter([note]))

    lines = capsys.readouterr().out.splitlines()
    assert "Note ID" in lines[0] and "Text and tags" in lines[0]
    assert lines[2].startswith(note.id)
    assert "".join(line.partition("|")[2].strip() for line in lines[2:]) == (
        "x" * 62 + "文" * 40 + "Tags: work, навчання"
    )
    assert all(len(line) + line.count("文") <= 64 for line in lines)


def test_narrow_interactive_terminal_uses_plain_output(monkeypatch, capsys):
    monkeypatch.setattr(ui.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(
        ui, "get_terminal_size", lambda: terminal_size((40, 24))
    )
    note = Note("Example text")

    ui.show_contacts([Contact("Ada Example")])
    ui.show_notes([note])

    assert capsys.readouterr().out.splitlines() == [
        "Ada Example",
        f"Note {note.id}",
        "Example text",
    ]


def test_birthdays_use_celebration_dates_and_fixed_today(capsys):
    contacts = [
        (Contact("Ada Example"), date(2026, 12, 31)),
        (Contact("Sam Example"), date(2027, 1, 1)),
        (Contact("Alex Example"), date(2027, 1, 3)),
    ]

    ui.show_birthdays(iter(contacts), today=date(2026, 12, 31))

    assert capsys.readouterr().out.splitlines() == [
        "Ada Example: 31.12.2026 (0 days left)",
        "Sam Example: 01.01.2027 (1 day left)",
        "Alex Example: 03.01.2027 (3 days left)",
    ]


def test_birthdays_default_to_local_today(monkeypatch, capsys):
    class FixedDate(date):
        @classmethod
        def today(cls):
            return cls(2026, 1, 1)

    monkeypatch.setattr(ui, "date", FixedDate)

    ui.show_birthdays([(Contact("Ada Example"), date(2026, 1, 2))])

    assert "1 day left" in capsys.readouterr().out
