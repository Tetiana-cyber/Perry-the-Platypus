"""CLI handlers for note commands.

Each handler asks for input through the shared ui module, calls the
NoteBook and reports the result. Errors are raised as ValueError and
shown by the command loop.
"""

from collections.abc import Callable

from assistant import ui
from assistant.notes import NoteBook

YES_ANSWERS = ("y", "yes")


def get_handlers(
    notes: NoteBook, on_change: Callable[[], None]
) -> dict[str, Callable[[], None]]:
    """Build the mapping used by the CLI to dispatch note commands."""

    def add_note() -> None:
        """Ask for text and add a note."""
        text = ui.prompt("Note text: ")
        note = notes.add_note(text)
        on_change()
        ui.success(f"Note '{note.id}' added.")

    def list_notes() -> None:
        """Show all notes with IDs and tags."""
        results = notes.list_notes()
        if not results:
            ui.info("No notes yet.")
            return
        ui.show_notes(results)

    def edit_note() -> None:
        """Replace the text of a note; save only if it changed."""
        note_id = ui.prompt("Note ID: ").strip()
        text = ui.prompt("New note text: ")
        previous_text = notes.get_note(note_id).text
        note = notes.update_note(note_id, text)
        if note.text == previous_text:
            ui.info("No changes to save.")
            return
        on_change()
        ui.success(f"Note '{note.id}' updated.")

    def delete_note() -> None:
        """Delete a note after confirmation."""
        note_id = ui.prompt("Note ID: ").strip()
        note = notes.get_note(note_id)
        answer = ui.prompt(f"Delete note '{note.id}'? (y/n): ")
        if answer.strip().casefold() not in YES_ANSWERS:
            ui.info("Deletion cancelled.")
            return
        notes.delete_note(note.id)
        on_change()
        ui.success(f"Note '{note.id}' deleted.")

    def find_note() -> None:
        """Show notes that contain the search text."""
        query = ui.prompt("Search text: ")
        results = notes.search_notes(query)
        if not results:
            ui.info("No matching notes found.")
            return
        ui.show_notes(results)

    def add_tag() -> None:
        """Add comma-separated tags to a note; save only if new."""
        note_id = ui.prompt("Note ID: ").strip()
        raw_tags = ui.prompt("Tags (comma-separated): ")
        tags = [part.strip() for part in raw_tags.split(",")]
        previous_tags = notes.get_note(note_id).tags.copy()
        note = notes.add_tags(note_id, tags)
        if note.tags == previous_tags:
            ui.info("No new tags to add.")
            return
        on_change()
        ui.success(f"Tags updated for note '{note.id}'.")

    def find_tag() -> None:
        """Show notes that have the tag."""
        tag = ui.prompt("Tag: ")
        results = notes.find_by_tag(tag)
        if not results:
            ui.info("No matching notes found.")
            return
        ui.show_notes(results)

    def sort_notes() -> None:
        """Show all notes ranked by the number of matching tags."""
        raw_tags = ui.prompt("Priority tags (comma-separated): ")
        tags = [part.strip() for part in raw_tags.split(",")]
        results = notes.sort_by_tags(tags)
        if not results:
            ui.info("No notes yet.")
            return
        ui.show_notes(results)

    return {
        "add-note": add_note,
        "list-notes": list_notes,
        "edit-note": edit_note,
        "delete-note": delete_note,
        "find-note": find_note,
        "add-tag": add_tag,
        "find-tag": find_tag,
        "sort-notes": sort_notes,
    }
