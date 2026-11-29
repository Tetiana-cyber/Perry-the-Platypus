"""Shared text input and output for the CLI."""

import sys
from collections.abc import Iterable
from datetime import date
from itertools import zip_longest
from shutil import get_terminal_size
from textwrap import wrap
from unicodedata import category, east_asian_width

from assistant.contacts import Contact
from assistant.notes import Note


def prompt(label: str) -> str:
    """Ask the user for a line of input."""
    return input(label)


def success(message: str) -> None:
    """Print a message about a completed action."""
    print(message)


def error(message: str) -> None:
    """Print an error message with the 'Error:' prefix."""
    print(f"Error: {message}")


def info(message: str) -> None:
    """Print a neutral message."""
    print(message)


def _display_width(text: str) -> int:
    """Return how many terminal cells the text takes.

    Wide characters count as two; combining marks count as zero.
    """
    return sum(
        2 if east_asian_width(char) in {"F", "W"} else 1
        for char in text
        if not category(char).startswith("M") and category(char) != "Cf"
    )


def _cell_lines(text: str, width: int) -> list[str]:
    """Wrap text to fit a table cell of the given width."""
    lines = []
    for paragraph in text.split("\n"):
        wrapped = wrap(paragraph, width) or [""]
        if any(_display_width(line) > width for line in wrapped):
            # Wide characters can occupy two terminal cells each.
            wrapped = wrap(paragraph, width // 2)
        lines.extend(wrapped)
    return lines


def _show_table(
    headings: tuple[str, str],
    rows: Iterable[tuple[str, str]],
    first_width: int,
    terminal_width: int,
) -> None:
    """Print rows as a two-column table that fits the terminal."""
    second_width = terminal_width - first_width - 3
    first_heading, second_heading = headings
    info(f"{first_heading:<{first_width}} | {second_heading}")
    info(f"{'-' * first_width}-+-{'-' * second_width}")
    for first, second in rows:
        for left, right in zip_longest(
            _cell_lines(first, first_width),
            _cell_lines(second, second_width),
            fillvalue="",
        ):
            padding = " " * (first_width - _display_width(left))
            info(f"{left}{padding} | {right}".rstrip())


def _contact_details(contact: Contact) -> Iterable[str]:
    """Yield 'Label: value' lines for the fields that are set."""
    birthday = contact.birthday
    fields = (
        ("Address", contact.address),
        ("Phone", contact.phone),
        ("Email", contact.email),
        ("Birthday", birthday.strftime("%d.%m.%Y") if birthday else None),
    )
    for label, value in fields:
        if value is not None:
            yield f"{label}: {value}"


def show_contacts(contacts: Iterable[Contact]) -> None:
    """Display contact names and the fields provided for each contact."""
    contacts = list(contacts)
    if not contacts:
        info("No contacts found.")
        return

    width = get_terminal_size().columns
    if sys.stdout.isatty() and width >= 64:
        _show_table(
            ("Name", "Contact details"),
            ((c.name, "\n".join(_contact_details(c))) for c in contacts),
            width // 3,
            width,
        )
        return

    for contact in contacts:
        info(contact.name)
        for detail in _contact_details(contact):
            info(f"  {detail}")


def _note_tags(note: Note) -> str:
    """Return the 'Tags: ...' line of a note."""
    return f"Tags: {', '.join(note.tags)}"


def _note_details(note: Note) -> str:
    """Return the note text with its tags line, if any."""
    if note.tags:
        return f"{note.text}\n{_note_tags(note)}"
    return note.text


def show_notes(notes: Iterable[Note]) -> None:
    """Display each note with its identifier and any tags."""
    notes = list(notes)
    if not notes:
        info("No notes found.")
        return

    width = get_terminal_size().columns
    if sys.stdout.isatty() and width >= 64:
        _show_table(
            ("Note ID", "Text and tags"),
            ((note.id, _note_details(note)) for note in notes),
            36,
            width,
        )
        return

    for note in notes:
        info(f"Note {note.id}")
        info(note.text)
        if note.tags:
            info(f"  {_note_tags(note)}")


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
