"""Command registry and interactive loop for the personal assistant."""

from collections.abc import Callable

from assistant import contact_commands, note_commands, ui
from assistant.contacts import AddressBook
from assistant.notes import NoteBook
from assistant.storage import SaveError
from assistant.suggestions import suggest_command


def run(
    book: AddressBook,
    notes: NoteBook,
    on_change: Callable[[], None],
    *,
    has_unsaved_changes: Callable[[], bool],
) -> None:
    """Dispatch commands until the user exits or input closes."""
    handlers: dict[str, Callable[[], None]] = {}
    exit_requested = False

    def show_help() -> None:
        """Print the sorted list of commands."""
        commands = "\n".join(f"  {name}" for name in sorted(handlers))
        ui.info(f"Commands:\n{commands}")

    def retry_save() -> None:
        """Save again after a failed save."""
        if not has_unsaved_changes():
            ui.info("No unsaved changes.")
            return
        on_change()
        ui.success("Changes saved.")

    def confirm_exit() -> bool:
        """Return True if it is safe to exit.

        With unsaved changes the user is asked first.
        """
        if not has_unsaved_changes():
            return True
        ui.error("There are unsaved changes. Use retry-save to save them.")
        try:
            answer = ui.prompt("Exit without saving? [y/N] ")
        except EOFError:
            ui.error("Input ended. Unsaved changes will be lost.")
            return True
        except KeyboardInterrupt:
            return False
        return answer.strip().casefold() in {"y", "yes"}

    def request_exit() -> None:
        """Handle exit and close: stop the loop if confirmed."""
        nonlocal exit_requested
        exit_requested = confirm_exit()

    command_groups = (
        contact_commands.get_handlers(book, on_change),
        note_commands.get_handlers(notes, on_change),
        {
            "help": show_help,
            "exit": request_exit,
            "close": request_exit,
            "retry-save": retry_save,
        },
    )
    for group in command_groups:
        for name, handler in group.items():
            if name in handlers:
                raise ValueError(f"Duplicate command name: {name}")
            handlers[name] = handler

    show_help()
    while not exit_requested:
        try:
            command = ui.prompt("Command: ").strip().casefold()
            if not command:
                ui.info("Enter a command or type help.")
            elif command in handlers:
                handlers[command]()
            else:
                suggestion = suggest_command(command, handlers)
                if suggestion is None:
                    ui.error(
                        "Unknown command. Type help for available commands."
                    )
                else:
                    ui.error(f"Unknown command. Did you mean '{suggestion}'?")
        except (EOFError, KeyboardInterrupt):
            if confirm_exit():
                return
        except SaveError as error:
            ui.error(f"Save failed: {error}")
            ui.info(
                "Changes are still in memory. Type retry-save to save them."
            )
        except ValueError as error:
            ui.error(str(error))
