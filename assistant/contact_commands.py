"""CLI handlers for contact commands.

Each handler asks for input through the shared ui module, calls the
AddressBook and reports the result. Input errors are shown with
ui.error() and never stop the program.
"""

import re
from collections.abc import Callable
from datetime import date

from assistant import ui
from assistant.contacts import (
    Address,
    AddressBook,
    Birthday,
    Contact,
    Email,
    Field,
    Phone,
)

CLEAR_MARK = "-"
YES_ANSWERS = ("y", "yes")

# (field, prompt label, Field class used to validate input right away)
OPTIONAL_FIELDS = (
    ("address", "Address", Address),
    ("phone", "Phone (10 digits)", Phone),
    ("email", "Email", Email),
    ("birthday", "Birthday (DD.MM.YYYY)", Birthday),
)


def _ask_optional(label: str, field_class: type[Field]) -> str | None:
    """Ask until the value is valid or empty. Empty input returns None."""
    while True:
        raw = ui.prompt(f"{label}, Enter to skip: ").strip()
        if not raw:
            return None
        try:
            field_class(raw)
        except ValueError as error:
            ui.error(str(error))
            continue
        return raw


def _show_value(value: object) -> object:
    """Format a value for an edit prompt; None is shown as '-'."""
    if value is None:
        return CLEAR_MARK
    if hasattr(value, "strftime"):
        return value.strftime("%d.%m.%Y")
    return value


def get_handlers(
    book: AddressBook, on_change: Callable[[], None]
) -> dict[str, Callable[[], None]]:
    """Return contact command handlers: {command name: handler}."""

    def add_contact() -> None:
        """Ask for the fields one by one and add a contact."""
        name = ui.prompt("Name: ").strip()
        if not name:
            ui.error("Name cannot be empty.")
            return
        try:
            book.get_contact(name)
        except ValueError:
            pass  # name is free
        else:
            ui.error(f"Contact '{name}' already exists.")
            return

        values = {
            field: _ask_optional(label, field_class)
            for field, label, field_class in OPTIONAL_FIELDS
        }
        try:
            contact = book.add_contact(name, **values)
        except ValueError as error:
            ui.error(str(error))
            return
        on_change()
        ui.success(f"Contact '{contact.name}' added.")

    def list_contacts() -> None:
        """Show all contacts."""
        contacts = book.list_contacts()
        if not contacts:
            ui.info("Address book is empty.")
            return
        ui.show_contacts(contacts)

    def edit_contact() -> None:
        """Change fields of a contact; save only if something changed."""
        try:
            contact = book.get_contact(ui.prompt("Contact name: "))
        except ValueError as error:
            ui.error(str(error))
            return

        ui.info(
            f"Editing '{contact.name}'. Enter keeps the old value, "
            f"'{CLEAR_MARK}' clears an optional field."
        )
        changes = {}
        labels = [("name", "Name", None), *OPTIONAL_FIELDS]
        for field, label, _ in labels:
            old_value = _show_value(getattr(contact, field))
            raw = ui.prompt(f"{label} [{old_value}]: ").strip()
            if not raw:
                continue
            if raw == CLEAR_MARK:
                if field == "name":
                    ui.error("Name is required and cannot be cleared.")
                    return
                changes[field] = None
            else:
                changes[field] = raw

        try:
            # Normalize the new values the same way the model stores them,
            # so retyping an old value is not counted as a change.
            candidate = Contact(**{**contact.values(), **changes})
            if candidate.values() == contact.values():
                ui.info("Nothing changed.")
                return
            updated = book.update_contact(contact.name, **changes)
        except ValueError as error:
            ui.error(f"{error} No changes were made.")
            return
        on_change()
        ui.success(f"Contact '{updated.name}' updated.")

    def delete_contact() -> None:
        """Delete a contact after confirmation."""
        try:
            contact = book.get_contact(ui.prompt("Contact name: "))
        except ValueError as error:
            ui.error(str(error))
            return
        answer = ui.prompt(f"Delete '{contact.name}'? (y/n): ")
        if answer.strip().casefold() not in YES_ANSWERS:
            ui.info("Deletion cancelled.")
            return
        book.delete_contact(contact.name)
        on_change()
        ui.success(f"Contact '{contact.name}' deleted.")

    def find_contact() -> None:
        """Search contacts by name or phone."""
        field = ui.prompt("Search by (name/phone): ").strip().casefold()
        query = ui.prompt("Search text: ")
        try:
            results = book.search_contacts(query, field=field)
        except ValueError as error:
            ui.error(str(error))
            return
        if not results:
            ui.info("No contacts found.")
            return
        ui.show_contacts(results)

    def birthdays() -> None:
        """Show birthdays exactly in N days or within the next N days."""
        raw_days = ui.prompt("Days from today: ").strip()
        if not re.fullmatch(r"[0-9]+", raw_days):
            ui.error("Days must be a non-negative whole number.")
            return
        mode = ui.prompt("Mode (exact/upcoming), Enter = exact: ")
        mode = mode.strip().casefold() or "exact"
        if mode not in ("exact", "upcoming"):
            ui.error("Mode must be 'exact' or 'upcoming'.")
            return
        # One "today" for both the model and the UI keeps dates consistent.
        today = date.today()
        try:
            items = book.upcoming_birthdays(
                int(raw_days), today=today, exact=(mode == "exact")
            )
        except ValueError as error:
            ui.error(str(error))
            return
        if not items:
            ui.info("No birthdays found for this period.")
            return
        ui.show_birthdays(items, today=today)

    return {
        "add-contact": add_contact,
        "list-contacts": list_contacts,
        "edit-contact": edit_contact,
        "delete-contact": delete_contact,
        "find-contact": find_contact,
        "birthdays": birthdays,
    }
