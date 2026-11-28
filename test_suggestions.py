"""Tests for command suggestions."""

import pytest

from assistant import contact_commands, note_commands
from assistant.contacts import AddressBook
from assistant.notes import NoteBook
from assistant.suggestions import suggest_command


@pytest.fixture
def registry():
    """Command names as the CLI builds them, not a hardcoded list."""
    handlers = {
        **contact_commands.get_handlers(AddressBook(), lambda: None),
        **note_commands.get_handlers(NoteBook(), lambda: None),
    }
    return [*handlers, "help", "exit", "close"]


@pytest.mark.parametrize(
    ("typo", "expected"),
    [
        ("brithdays", "birthdays"),
        ("add-contct", "add-contact"),
        ("list-note", "list-notes"),
        ("hepl", "help"),
    ],
)
def test_typo_suggests_closest_command(registry, typo, expected):
    assert suggest_command(typo, registry) == expected


def test_trim_and_case_are_ignored(registry):
    assert suggest_command("  BRITHDAYS  ", registry) == "birthdays"


def test_exact_command_returns_itself(registry):
    assert suggest_command("birthdays", registry) == "birthdays"


@pytest.mark.parametrize("text", ["xyz", "qwertyuiop", "1234"])
def test_no_similar_command(registry, text):
    assert suggest_command(text, registry) is None


@pytest.mark.parametrize("text", ["", "   "])
def test_empty_input(registry, text):
    assert suggest_command(text, registry) is None


def test_empty_registry():
    assert suggest_command("birthdays", []) is None


def test_returns_name_as_registered():
    assert suggest_command("add-note", ["Add-Note"]) == "Add-Note"


def test_accepts_any_iterable_of_names():
    commands = (name for name in ["birthdays", "help"])
    assert suggest_command("brithdays", commands) == "birthdays"


def test_suggestion_never_runs_a_handler():
    called = []
    handlers = {"birthdays": lambda: called.append("birthdays")}
    assert suggest_command("brithdays", handlers) == "birthdays"
    assert called == []
