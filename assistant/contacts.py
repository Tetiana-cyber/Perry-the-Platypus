"""Contact models and address book business logic.

Models never call input()/print() and never touch storage.
Invalid data always raises ValueError and leaves existing data unchanged.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta

DATE_INPUT_FORMAT = "%d.%m.%Y"
# Earliest accepted birth year; rejects typos such as 0001 or 1090.
MIN_BIRTH_YEAR = 1900
CONTACT_FIELDS = ("name", "address", "phone", "email", "birthday")


class Field[T]:
    """Base class for a validated contact field."""

    def __init__(self, value: object) -> None:
        """Store the value after validating it."""
        self.value = value

    @property
    def value(self) -> T:
        """Return the validated value."""
        return self._value

    @value.setter
    def value(self, new_value: object) -> None:
        self._value = self.validate(new_value)

    def validate(self, value: object) -> T:
        """Check and normalize the value. Subclasses override this."""
        return value

    def __str__(self) -> str:
        """Return the value as text."""
        return str(self.value)


class Name(Field[str]):
    """Required contact name: trimmed, not empty."""

    def validate(self, value):
        """Return the trimmed name; raise ValueError if it is empty."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Name cannot be empty.")
        return value.strip()


class Address(Field[str]):
    """Free-text address: trimmed, not empty."""

    def validate(self, value):
        """Return the trimmed address; raise ValueError if it is empty."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Address cannot be empty.")
        return value.strip()


class Phone(Field[str]):
    """Local phone number: exactly 10 ASCII digits, stored as str."""

    def validate(self, value):
        """Return the phone if it has exactly 10 ASCII digits."""
        if not isinstance(value, str):
            raise ValueError("Phone must be text.")
        value = value.strip()
        # [0-9] instead of \d: \d also matches non-ASCII digits.
        if not re.fullmatch(r"[0-9]{10}", value):
            raise ValueError(
                "Phone must contain exactly 10 digits, e.g. 0501234567."
            )
        return value


class Email(Field[str]):
    """Basic syntax check only; the address is not verified to exist."""

    def validate(self, value):
        """Return the email if it has one @ and a dotted domain."""
        if not isinstance(value, str):
            raise ValueError("Email must be text.")
        value = value.strip()
        error = ValueError("Invalid email, expected e.g. name@example.com.")
        if any(char.isspace() for char in value) or value.count("@") != 1:
            raise error
        local, domain = value.split("@")
        if not local or "." not in domain:
            raise error
        if not all(domain.split(".")):  # no empty part: "a..b", ".com"
            raise error
        return value


class Birthday(Field[date]):
    """Real date from MIN_BIRTH_YEAR up to today.

    Accepts a date object or a DD.MM.YYYY string; leading zeros in day
    and month are optional (1.2.1990), the year needs four digits.
    """

    def validate(self, value):
        """Return a date between MIN_BIRTH_YEAR and today."""
        if isinstance(value, datetime):
            value = value.date()
        elif isinstance(value, str):
            try:
                value = datetime.strptime(
                    value.strip(), DATE_INPUT_FORMAT
                ).date()
            except ValueError:
                raise ValueError(
                    "Birthday must be a real date in DD.MM.YYYY format."
                ) from None
        elif not isinstance(value, date):
            raise ValueError("Birthday must be a date.")
        if value.year < MIN_BIRTH_YEAR:
            raise ValueError(
                f"Birthday year must be {MIN_BIRTH_YEAR} or later."
            )
        if value > date.today():
            raise ValueError("Birthday cannot be in the future.")
        return value


def _optional_field(field_class: type[Field], value: object) -> Field | None:
    """Return None for an empty optional value, otherwise a Field."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return field_class(value)


class Contact:
    """A contact composed of Field objects.

    Public properties return plain values (str, date or None).
    """

    def __init__(
        self,
        name: str,
        *,
        address: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        birthday: date | str | None = None,
    ) -> None:
        """Validate every field; empty optional values become None."""
        self._name = Name(name)
        self._address = _optional_field(Address, address)
        self._phone = _optional_field(Phone, phone)
        self._email = _optional_field(Email, email)
        self._birthday = _optional_field(Birthday, birthday)

    @property
    def name(self) -> str:
        """Return the contact name."""
        return self._name.value

    @property
    def address(self) -> str | None:
        """Return the address or None."""
        return self._address.value if self._address else None

    @property
    def phone(self) -> str | None:
        """Return the phone number or None."""
        return self._phone.value if self._phone else None

    @property
    def email(self) -> str | None:
        """Return the email or None."""
        return self._email.value if self._email else None

    @property
    def birthday(self) -> date | None:
        """Return the birthday or None."""
        return self._birthday.value if self._birthday else None

    def values(self) -> dict:
        """Return all fields as a dict of plain values."""
        return {field: getattr(self, field) for field in CONTACT_FIELDS}

    def to_dict(self) -> dict:
        """Return a JSON-ready record with the birthday as YYYY-MM-DD."""
        data = self.values()
        if self.birthday:
            data["birthday"] = self.birthday.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict) -> Contact:
        """Restore a contact from JSON data, applying the same validation."""
        if not isinstance(data, dict) or "name" not in data:
            raise ValueError("Invalid contact record.")
        birthday = data.get("birthday")
        if birthday is not None:
            birthday = _parse_iso_date(birthday)
        return cls(
            data["name"],
            address=data.get("address"),
            phone=data.get("phone"),
            email=data.get("email"),
            birthday=birthday,
        )

    def __repr__(self) -> str:
        """Return a short debug form with the name."""
        return f"Contact({self.name!r})"


def _parse_iso_date(value: object) -> date:
    """Read a stored date: strictly YYYY-MM-DD, as to_dict writes it.

    date.fromisoformat alone also accepts "20000201" and "2000-W05-2".
    """
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value
    ):
        raise ValueError(f"Invalid birthday in record: {value!r}.")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"Invalid birthday in record: {value!r}.") from None


def _key(name: str) -> str:
    """Contact key: trimmed, case-insensitive name."""
    if not isinstance(name, str):
        raise ValueError("Name must be text.")
    return name.strip().casefold()


def _birthday_in_year(birthday: date, year: int) -> date:
    """Birthday date in the given year; 29.02 becomes 28.02 if needed."""
    try:
        return birthday.replace(year=year)
    except ValueError:
        return date(year, 2, 28)


class AddressBook:
    """Collection of contacts in insertion order, keyed by name."""

    def __init__(self) -> None:
        """Create an empty address book."""
        self._contacts: dict[str, Contact] = {}

    def add_contact(
        self,
        name: str,
        *,
        address: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        birthday: date | str | None = None,
    ) -> Contact:
        """Validate and add a new contact.

        Raises ValueError if a field is invalid or the name already
        exists (names are compared without case).
        """
        contact = Contact(
            name,
            address=address,
            phone=phone,
            email=email,
            birthday=birthday,
        )
        key = _key(contact.name)
        if key in self._contacts:
            raise ValueError(f"Contact '{contact.name}' already exists.")
        self._contacts[key] = contact
        return contact

    def get_contact(self, name: str) -> Contact:
        """Return the contact with this name; raise ValueError if missing."""
        key = _key(name)
        if key not in self._contacts:
            raise ValueError(f"Contact '{name.strip()}' not found.")
        return self._contacts[key]

    def list_contacts(self) -> list[Contact]:
        """Return all contacts in the order they were added."""
        return list(self._contacts.values())

    def update_contact(self, name: str, /, **changes: object) -> Contact:
        """Change any fields; None or "" clears an optional field.

        `name` is positional-only, so changes may contain name=... too.

        A new Contact is validated first, so a failed update
        leaves the old contact untouched.
        """
        unknown = set(changes) - set(CONTACT_FIELDS)
        if unknown:
            raise ValueError(f"Unknown field: {', '.join(sorted(unknown))}.")
        old_key = _key(name)
        old_contact = self.get_contact(name)

        values = old_contact.values()
        values.update(changes)
        new_contact = Contact(**values)

        new_key = _key(new_contact.name)
        if new_key != old_key and new_key in self._contacts:
            raise ValueError(f"Contact '{new_contact.name}' already exists.")

        # Rebuild the dict so a renamed contact keeps its position.
        self._contacts = {
            (new_key if key == old_key else key): (
                new_contact if key == old_key else contact
            )
            for key, contact in self._contacts.items()
        }
        return new_contact

    def delete_contact(self, name: str) -> None:
        """Delete the contact; raise ValueError if it does not exist."""
        self.get_contact(name)  # raises ValueError if missing
        del self._contacts[_key(name)]

    def search_contacts(
        self, query: str, *, field: str = "name"
    ) -> list[Contact]:
        """Substring search by name (case-insensitive) or phone digits."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty.")
        query = query.strip()
        if field == "name":
            query = query.casefold()
            return [
                contact
                for contact in self._contacts.values()
                if query in contact.name.casefold()
            ]
        if field == "phone":
            if not re.fullmatch(r"[0-9]+", query):
                raise ValueError("Phone search accepts digits only.")
            return [
                contact
                for contact in self._contacts.values()
                if contact.phone and query in contact.phone
            ]
        raise ValueError("Search field must be 'name' or 'phone'.")

    def upcoming_birthdays(
        self, days: int, *, today: date | None = None, exact: bool = False
    ) -> list[tuple[Contact, date]]:
        """Return (contact, celebration date) pairs.

        exact=True: birthdays falling exactly on today + days.
        exact=False: nearest birthday in [today, today + days].
        Sorted by date, then by name.
        """
        if isinstance(days, bool) or not isinstance(days, int) or days < 0:
            raise ValueError("Days must be a non-negative integer.")
        today = today or date.today()
        try:
            end = today + timedelta(days=days)
        except OverflowError:
            raise ValueError("Days value is too large.") from None

        result = []
        for contact in self._contacts.values():
            if contact.birthday is None:
                continue
            if exact:
                celebration = _birthday_in_year(contact.birthday, end.year)
                if celebration != end:
                    continue
            else:
                celebration = _birthday_in_year(contact.birthday, today.year)
                if celebration < today:
                    if today.year == date.max.year:
                        continue  # no next year to look at
                    celebration = _birthday_in_year(
                        contact.birthday, today.year + 1
                    )
                if celebration > end:
                    continue
            result.append((contact, celebration))

        result.sort(key=lambda item: (item[1], item[0].name.casefold()))
        return result

    def to_dict(self) -> list[dict]:
        """Return all contacts as JSON-ready records."""
        return [contact.to_dict() for contact in self._contacts.values()]

    @classmethod
    def from_dict(cls, data: list[dict]) -> AddressBook:
        """Restore a book from a list of records; duplicates are an error."""
        if not isinstance(data, list):
            raise ValueError("Contacts data must be a list.")
        book = cls()
        for record in data:
            contact = Contact.from_dict(record)
            key = _key(contact.name)
            if key in book._contacts:
                raise ValueError(f"Duplicate contact '{contact.name}'.")
            book._contacts[key] = contact
        return book
