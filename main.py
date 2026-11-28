"""Compose the application and start the CLI."""

from pathlib import Path

from assistant import cli, storage, ui
from assistant.contacts import AddressBook
from assistant.notes import NoteBook


def main() -> None:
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
        return dirty

    cli.run(book, notes, on_change, has_unsaved_changes=has_unsaved_changes)


if __name__ == "__main__":
    main()
