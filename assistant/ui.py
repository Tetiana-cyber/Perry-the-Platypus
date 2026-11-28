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
    """Display contact names and the fields provided for each contact."""
    contacts = list(contacts)
    if not contacts:
        info("No contacts found.")
        return

    for contact in contacts:
        info(contact.name)
        birthday = contact.birthday
        fields = (
            ("Address", contact.address),
            ("Phone", contact.phone),
            ("Email", contact.email),
            ("Birthday", birthday.strftime("%d.%m.%Y") if birthday else None),
        )
        for label, value in fields:
            if value is not None:
                info(f"  {label}: {value}")


def show_notes(notes: Iterable[Note]) -> None:
    """Display each note with its identifier and any tags."""
    notes = list(notes)
    if not notes:
        info("No notes found.")
        return

    for note in notes:
        info(f"Note {note.id}")
        info(note.text)
        if note.tags:
            info(f"  Tags: {', '.join(note.tags)}")


def show_birthdays(
    items: Iterable[tuple[Contact, date]], *, today: date | None = None
) -> None:
    """Display celebration dates and how many days remain until each one."""
    items = list(items)
    if not items:
        info("No upcoming birthdays found.")
        return

    if today is None:
        today = date.today()
    for contact, celebration_date in items:
        days_left = (celebration_date - today).days
        unit = "day" if days_left == 1 else "days"
        info(
            f"{contact.name}: {celebration_date:%d.%m.%Y} "
            f"({days_left} {unit} left)"
        )
