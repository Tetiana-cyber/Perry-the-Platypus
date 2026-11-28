"""Shared text input and output for the CLI."""

from collections.abc import Iterable
from datetime import date

from assistant.contacts import Contact
from assistant.notes import Note


def prompt(label: str) -> str:
    return input(label)


def success(message: str) -> None:
    print(message)


def error(message: str) -> None:
    print(f"Error: {message}")


def info(message: str) -> None:
    print(message)


def show_contacts(contacts: Iterable[Contact]) -> None:
    """Reserve the shared formatter for contact records."""
    raise NotImplementedError("Contact formatting is not available yet.")


def show_notes(notes: Iterable[Note]) -> None:
    """Reserve the shared formatter for note records."""
    raise NotImplementedError("Note formatting is not available yet.")


def show_birthdays(
    items: Iterable[tuple[Contact, date]], *, today: date | None = None
) -> None:
    """Reserve the shared formatter for upcoming birthday records."""
    raise NotImplementedError("Birthday formatting is not available yet.")
