"""Compose the application and start the CLI.

The ``perry`` command, ``python -m assistant`` and ``main.py`` all call
:func:`main` from this module.
"""

import sys
from pathlib import Path

from assistant import cli, storage, ui
from assistant.contacts import AddressBook
from assistant.notes import NoteBook


def _keep_output_printable() -> None:
    """Print characters the terminal cannot encode as escapes.

    A terminal in cp1252 or another non-UTF-8 encoding would otherwise
    raise UnicodeEncodeError on the first Cyrillic name or path.
    """
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(errors="backslashreplace")


def main() -> None:
    """Load saved data, run the command loop and save every change."""
    _keep_output_printable()
    path = Path.home() / ".personal_assistant" / "data.json"
    try:
        data = storage.load_data(path)
        book = AddressBook.from_dict(data["contacts"])
        notes = NoteBook.from_dict(data["notes"])
    except (OSError, ValueError) as error:
        # Never start with empty books here: the first save would
        # overwrite the user's file.
        ui.error(f"Could not load data: {error}")
        ui.info(f"The data file was not changed: {path}")
        ui.info("Fix or move this file, then start the assistant again.")
        return

    dirty = False

    def on_change() -> None:
        """Save both books; raise SaveError if writing fails."""
        nonlocal dirty
        dirty = True
        try:
            storage.save_data(
                {
                    "schema_version": 1,
                    "contacts": book.to_dict(),
                    "notes": notes.to_dict(),
                },
                path,
            )
        except (OSError, TypeError, ValueError) as error:
            raise storage.SaveError(str(error)) from error
        dirty = False

    def has_unsaved_changes() -> bool:
        """Return True if the last save failed."""
        return dirty

    cli.run(book, notes, on_change, has_unsaved_changes=has_unsaved_changes)
