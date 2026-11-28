"""Contact models and address book interfaces."""

from __future__ import annotations

from datetime import date


class Field[T]:
    """Store a single contact field value."""

    def __init__(self, value: T) -> None:
        self.value = value


class Name(Field[str]):
    """Store a contact name."""


class Address(Field[str]):
    """Store a postal address."""


class Phone(Field[str]):
    """Store a phone number."""


class Email(Field[str]):
    """Store an email address."""


class Birthday(Field[date]):
    """Store a birth date."""


class Contact:
    """Compose fields and expose their values to callers."""

    def __init__(
        self,
        name: str,
        *,
        address: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        birthday: date | None = None,
    ) -> None:
        self._name = Name(name)
        self._address = Address(address) if address is not None else None
        self._phone = Phone(phone) if phone is not None else None
        self._email = Email(email) if email is not None else None
        self._birthday = Birthday(birthday) if birthday is not None else None

    @property
    def name(self) -> str:
        return self._name.value

    @property
    def address(self) -> str | None:
        return None if self._address is None else self._address.value

    @property
    def phone(self) -> str | None:
        return None if self._phone is None else self._phone.value

    @property
    def email(self) -> str | None:
        return None if self._email is None else self._email.value

    @property
    def birthday(self) -> date | None:
        return None if self._birthday is None else self._birthday.value

    def to_dict(self) -> dict:
        raise NotImplementedError(
            "Contact serialization is not available yet."
        )

    @classmethod
    def from_dict(cls, data: dict) -> Contact:
        raise NotImplementedError("Contact restoration is not available yet.")


class AddressBook:
    """Hold the contact collection for the application."""

    def __init__(self) -> None:
        self._contacts: dict[str, Contact] = {}

    def add_contact(
        self,
        name: str,
        *,
        address: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        birthday: date | None = None,
    ) -> Contact:
        raise NotImplementedError("Adding contacts is not available yet.")

    def get_contact(self, name: str) -> Contact:
        raise NotImplementedError("Contact lookup is not available yet.")

    def list_contacts(self) -> list[Contact]:
        return list(self._contacts.values())

    def update_contact(self, name: str, /, **changes: object) -> Contact:
        raise NotImplementedError("Editing contacts is not available yet.")

    def delete_contact(self, name: str) -> None:
        raise NotImplementedError("Deleting contacts is not available yet.")

    def search_contacts(
        self, query: str, *, field: str = "name"
    ) -> list[Contact]:
        raise NotImplementedError("Searching contacts is not available yet.")

    def upcoming_birthdays(
        self, days: int, *, today: date | None = None, exact: bool = False
    ) -> list[tuple[Contact, date]]:
        raise NotImplementedError("Birthday lookup is not available yet.")

    def to_dict(self) -> list[dict]:
        return [contact.to_dict() for contact in self.list_contacts()]

    @classmethod
    def from_dict(cls, data: list[dict]) -> AddressBook:
        if data != []:
            raise NotImplementedError("Loading contacts is not available yet.")
        return cls()
