"""Command names reserved for note handlers."""

from collections.abc import Callable

from assistant import ui
from assistant.notes import NoteBook


def get_handlers(
    notes: NoteBook, on_change: Callable[[], None]
) -> dict[str, Callable[[], None]]:
    """Build the mapping used by the CLI to dispatch note commands."""

    def unavailable() -> None:
        ui.info("Note commands are not available yet.")

    return {
        "add-note": unavailable,
        "list-notes": unavailable,
        "edit-note": unavailable,
        "delete-note": unavailable,
        "find-note": unavailable,
        "add-tag": unavailable,
        "find-tag": unavailable,
        "sort-notes": unavailable,
    }
