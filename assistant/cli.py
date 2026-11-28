"""Command registry and interactive loop for the starter application."""

from collections.abc import Callable

from assistant import contact_commands, note_commands, ui
from assistant.contacts import AddressBook
from assistant.notes import NoteBook
from assistant.storage import SaveError


def run(
    book: AddressBook,
    notes: NoteBook,
    on_change: Callable[[], None],
    *,
    has_unsaved_changes: Callable[[], bool],
) -> None:
    """Dispatch commands until the user exits or input closes."""
    handlers: dict[str, Callable[[], bool | None]] = {
        **contact_commands.get_handlers(book, on_change),
        **note_commands.get_handlers(notes, on_change),
    }

    def show_help() -> None:
        ui.info("Commands: " + ", ".join(sorted(handlers)))

    handlers["help"] = show_help

    def confirm_exit() -> bool:
        if not has_unsaved_changes():
            return True
        ui.error("There are unsaved changes.")
        try:
            answer = ui.prompt("Exit without saving? [y/N] ")
        except (EOFError, KeyboardInterrupt):
            ui.error("Input ended. Unsaved changes will be lost.")
            return True
        return answer.strip().casefold() in {"y", "yes"}

    handlers["exit"] = handlers["close"] = confirm_exit
    show_help()
    while True:
        try:
            command = ui.prompt("Command: ").strip().casefold()
            if not command:
                ui.info("Enter a command or type help.")
            elif command in {"exit", "close"}:
                if handlers[command]():
                    return
            elif command in handlers:
                handlers[command]()
            else:
                ui.error("Unknown command. Type help for available commands.")
        except EOFError:
            if has_unsaved_changes():
                ui.error("Input ended. Unsaved changes will be lost.")
            return
        except KeyboardInterrupt:
            if confirm_exit():
                return
        except SaveError as error:
            ui.error(f"Changes are still in memory. Save failed: {error}")
        except ValueError as error:
            ui.error(str(error))
