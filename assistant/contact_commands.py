"""Command names reserved for contact handlers."""

from collections.abc import Callable

from assistant import ui
from assistant.contacts import AddressBook


def get_handlers(
    book: AddressBook, on_change: Callable[[], None]
) -> dict[str, Callable[[], None]]:
    """Build the mapping used by the CLI to dispatch contact commands."""

    def unavailable() -> None:
        ui.info("Contact commands are not available yet.")

    return {
        "add-contact": unavailable,
        "list-contacts": unavailable,
        "edit-contact": unavailable,
        "delete-contact": unavailable,
        "find-contact": unavailable,
        "birthdays": unavailable,
    }
