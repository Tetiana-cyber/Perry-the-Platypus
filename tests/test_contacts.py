"""Tests for contact models, AddressBook and contact command handlers."""

from datetime import date, timedelta

import pytest

from assistant import contact_commands
from assistant.contacts import (
    Address,
    AddressBook,
    Birthday,
    Contact,
    Email,
    Field,
    Name,
    Phone,
)

TODAY = date(2026, 11, 27)


@pytest.fixture
def book():
    book = AddressBook()
    book.add_contact(
        "Anna",
        address="Kyiv, Khreshchatyk 1",
        phone="0501234567",
        email="anna@example.com",
        birthday="01.12.1990",
    )
    book.add_contact("Joann", phone="0679990000", birthday="27.11.1985")
    book.add_contact("Bob")
    return book


# ---------- AB-01: fields and validation ----------


def test_fields_inherit_from_field():
    for field_class in (Name, Address, Phone, Email, Birthday):
        assert issubclass(field_class, Field)


def test_contact_only_name_required_others_none():
    contact = Contact("  Anna  ", address="", phone="  ", email=None)
    assert contact.name == "Anna"
    assert contact.address is None
    assert contact.phone is None
    assert contact.email is None
    assert contact.birthday is None


@pytest.mark.parametrize("name", ["", "   ", None])
def test_name_invalid(name):
    with pytest.raises(ValueError):
        Contact(name)


def test_address_trim_and_inner_spaces():
    assert Address("  Kyiv,  Main st 1 ").value == "Kyiv,  Main st 1"
    with pytest.raises(ValueError):
        Address("   ")


def test_phone_valid_keeps_leading_zero():
    assert Phone("0501234567").value == "0501234567"


@pytest.mark.parametrize(
    "phone",
    ["123", "+380501234567", "050123456a", "050 123 4567", "٠٥٠١٢٣٤٥٦٧"],
)
def test_phone_invalid(phone):
    with pytest.raises(ValueError):
        Phone(phone)


def test_email_valid():
    assert Email("a@b.com").value == "a@b.com"


@pytest.mark.parametrize(
    "email",
    ["a@b", "a@@b.com", "@b.com", "a@.com", "a@b.", "a@b..com", "a b@c.com"],
)
def test_email_invalid(email):
    with pytest.raises(ValueError):
        Email(email)


def test_birthday_valid_and_stored_as_date():
    assert Birthday("05.03.1990").value == date(1990, 3, 5)


@pytest.mark.parametrize("value", ["31.02.1990", "1990-03-05", "abc"])
def test_birthday_invalid_format_or_date(value):
    with pytest.raises(ValueError):
        Birthday(value)


def test_birthday_in_future_invalid():
    tomorrow = date.today() + timedelta(days=1)
    with pytest.raises(ValueError):
        Birthday(tomorrow.strftime("%d.%m.%Y"))


def test_birthday_today_valid():
    assert Birthday(date.today()).value == date.today()


def test_invalid_field_does_not_create_contact(book):
    with pytest.raises(ValueError):
        book.add_contact("Carl", phone="123")
    with pytest.raises(ValueError):
        book.get_contact("Carl")


# ---------- AB-02: CRUD and serialization ----------


def test_list_contacts_in_book_order(book):
    assert [c.name for c in book.list_contacts()] == ["Anna", "Joann", "Bob"]


def test_duplicate_name_case_insensitive(book):
    with pytest.raises(ValueError):
        book.add_contact("  ANNA ")
    assert book.get_contact("anna").phone == "0501234567"


def test_unknown_contact(book):
    with pytest.raises(ValueError):
        book.get_contact("Nobody")
    with pytest.raises(ValueError):
        book.delete_contact("Nobody")


def test_update_fields_and_clear(book):
    book.update_contact("anna", phone="0670000000", address=None)
    anna = book.get_contact("Anna")
    assert anna.phone == "0670000000"
    assert anna.address is None
    assert anna.email == "anna@example.com"


def test_rename_keeps_order(book):
    book.update_contact("Anna", name="Hanna")
    assert [c.name for c in book.list_contacts()] == ["Hanna", "Joann", "Bob"]
    with pytest.raises(ValueError):
        book.get_contact("Anna")


def test_rename_same_name_other_case_allowed(book):
    book.update_contact("anna", name="ANNA")
    assert book.get_contact("anna").name == "ANNA"


def test_rename_to_existing_name_fails(book):
    with pytest.raises(ValueError):
        book.update_contact("Anna", name="bob")
    assert book.get_contact("Anna").name == "Anna"


def test_invalid_update_changes_nothing(book):
    before = book.get_contact("Anna").to_dict()
    with pytest.raises(ValueError):
        book.update_contact("Anna", phone="0991112233", email="bad@")
    assert book.get_contact("Anna").to_dict() == before


def test_update_unknown_field(book):
    with pytest.raises(ValueError):
        book.update_contact("Anna", age=30)


def test_delete_contact(book):
    book.delete_contact("BOB")
    assert [c.name for c in book.list_contacts()] == ["Anna", "Joann"]


def test_to_dict_iso_birthday():
    contact = Contact("Anna", birthday="01.12.1990")
    assert contact.to_dict() == {
        "name": "Anna",
        "address": None,
        "phone": None,
        "email": None,
        "birthday": "1990-12-01",
    }


def test_round_trip_keeps_all_fields_and_unicode(book):
    book.add_contact("Ганна Їжак", address="Київ, вул. Січових 5")
    restored = AddressBook.from_dict(book.to_dict())
    assert restored.to_dict() == book.to_dict()
    assert restored.get_contact("anna").phone == "0501234567"
    assert restored.get_contact("ганна їжак").address.startswith("Київ")


@pytest.mark.parametrize(
    "data",
    [
        [{"name": "A", "phone": "123"}],
        [{"name": "A", "birthday": "31.02.1990"}],
        [{"name": "A", "birthday": "20000201"}],
        [{"name": "A", "birthday": "2000-W05-2"}],
        [{"name": "A", "birthday": "2000-2-1"}],
        [{"name": "A", "birthday": "2000-02-30"}],
        [{"name": "A", "birthday": 20000201}],
        [{"phone": "0501234567"}],
        [{"name": "A"}, {"name": "a"}],
        {"name": "A"},
    ],
)
def test_from_dict_invalid_data(data):
    with pytest.raises(ValueError):
        AddressBook.from_dict(data)


# ---------- AB-03: search ----------


def test_search_by_name_substring_case_insensitive(book):
    result = book.search_contacts("  ann ", field="name")
    assert [c.name for c in result] == ["Anna", "Joann"]


def test_search_by_phone_substring(book):
    assert [c.name for c in book.search_contacts("050", field="phone")] == [
        "Anna"
    ]
    assert book.search_contacts("777", field="phone") == []


@pytest.mark.parametrize(
    "query, field",
    [("", "name"), ("   ", "phone"), ("05a", "phone"), ("ann", "email")],
)
def test_search_invalid(book, query, field):
    with pytest.raises(ValueError):
        book.search_contacts(query, field=field)


def test_search_does_not_change_book(book):
    before = book.to_dict()
    book.search_contacts("a")
    assert book.to_dict() == before


# ---------- AB-04: birthdays ----------


def _names(items):
    return [contact.name for contact, _ in items]


def test_birthdays_exact(book):
    # Anna 01.12 is 4 days after 27.11.
    result = book.upcoming_birthdays(4, today=TODAY, exact=True)
    assert result[0][1] == date(2026, 12, 1)
    assert _names(result) == ["Anna"]
    assert book.upcoming_birthdays(3, today=TODAY, exact=True) == []


def test_birthdays_zero_is_today(book):
    assert _names(book.upcoming_birthdays(0, today=TODAY)) == ["Joann"]
    assert _names(book.upcoming_birthdays(0, today=TODAY, exact=True)) == [
        "Joann"
    ]


def test_birthdays_upcoming_sorted_and_skips_missing(book):
    result = book.upcoming_birthdays(10, today=TODAY)
    assert _names(result) == ["Joann", "Anna"]  # Bob has no birthday


def test_birthdays_same_date_sorted_by_name():
    book = AddressBook()
    book.add_contact("Zoe", birthday="01.12.2000")
    book.add_contact("adam", birthday="01.12.1999")
    assert _names(book.upcoming_birthdays(4, today=TODAY)) == ["adam", "Zoe"]


def test_birthdays_year_boundary():
    book = AddressBook()
    book.add_contact("Jan", birthday="02.01.2000")
    today = date(2026, 12, 30)
    assert book.upcoming_birthdays(3, today=today, exact=True) == [
        (book.get_contact("Jan"), date(2027, 1, 2))
    ]
    assert _names(book.upcoming_birthdays(5, today=today)) == ["Jan"]


def test_birthdays_leap_day_in_common_year():
    book = AddressBook()
    book.add_contact("Leap", birthday="29.02.2000")
    today = date(2027, 2, 20)
    result = book.upcoming_birthdays(8, today=today, exact=True)
    assert result[0][1] == date(2027, 2, 28)
    leap_year = book.upcoming_birthdays(9, today=date(2028, 2, 20))
    assert leap_year[0][1] == date(2028, 2, 29)


def test_birthdays_large_n():
    book = AddressBook()
    book.add_contact("Anna", birthday="01.12.1990")
    # Exact: 01.12.2027 is 369 days after 27.11.2026.
    exact = book.upcoming_birthdays(369, today=TODAY, exact=True)
    assert exact[0][1] == date(2027, 12, 1)
    # Upcoming: each contact once, at the nearest date.
    upcoming = book.upcoming_birthdays(1000, today=TODAY)
    assert upcoming == [(book.get_contact("Anna"), date(2026, 12, 1))]


@pytest.mark.parametrize("days", [-1, 1.5, "3", True, None])
def test_birthdays_invalid_days(book, days):
    with pytest.raises(ValueError):
        book.upcoming_birthdays(days, today=TODAY)


def test_birthdays_overflow(book):
    with pytest.raises(ValueError):
        book.upcoming_birthdays(10**9, today=TODAY)


# ---------- handlers (ui is replaced with a fake) ----------


class FakeUI:
    def __init__(self, answers):
        self.answers = list(answers)
        self.messages = []
        self.shown = None

    def prompt(self, label):
        return self.answers.pop(0)

    def success(self, message):
        self.messages.append(("ok", message))

    def error(self, message):
        self.messages.append(("error", message))

    def info(self, message):
        self.messages.append(("info", message))

    def show_contacts(self, contacts):
        self.shown = contacts

    def show_birthdays(self, items, *, today=None):
        self.shown = items
        self.today = today


@pytest.fixture
def run(monkeypatch, book):
    """Run a command with given answers; return (fake ui, save calls)."""

    def _run(command, *answers):
        fake = FakeUI(answers)
        monkeypatch.setattr(contact_commands, "ui", fake)
        saves = []
        handlers = contact_commands.get_handlers(book, lambda: saves.append(1))
        handlers[command]()
        return fake, len(saves)

    return _run


def test_handlers_registry(book):
    handlers = contact_commands.get_handlers(book, lambda: None)
    assert set(handlers) == {
        "add-contact",
        "list-contacts",
        "edit-contact",
        "delete-contact",
        "find-contact",
        "birthdays",
    }


def test_add_contact_handler_reprompts_invalid(run, book):
    fake, saves = run(
        "add-contact", "Carl", "", "123", "0501112233", "", "01.01.2000"
    )
    assert saves == 1
    assert book.get_contact("carl").phone == "0501112233"
    assert fake.messages[0][0] == "error"  # "123" was rejected
    assert fake.messages[-1][0] == "ok"


def test_add_contact_handler_duplicate(run):
    fake, saves = run("add-contact", "anna")
    assert saves == 0
    assert fake.messages == [("error", "Contact 'anna' already exists.")]


def test_list_contacts_handler_empty(run, book):
    for contact in book.list_contacts():
        book.delete_contact(contact.name)
    fake, _ = run("list-contacts")
    assert fake.messages == [("info", "Address book is empty.")]


def test_edit_handler_enter_keeps_dash_clears(run, book):
    # name, address, phone, email, birthday
    _, saves = run("edit-contact", "anna", "", "-", "0670000000", "", "")
    anna = book.get_contact("Anna")
    assert saves == 1
    assert anna.address is None
    assert anna.phone == "0670000000"
    assert anna.email == "anna@example.com"


def test_edit_handler_invalid_changes_nothing(run, book):
    before = book.get_contact("Anna").to_dict()
    fake, saves = run("edit-contact", "anna", "Hanna", "", "12", "", "")
    assert saves == 0
    assert fake.messages[-1][0] == "error"
    assert book.get_contact("Anna").to_dict() == before


def test_delete_handler_cancel_and_confirm(run, book):
    _, saves = run("delete-contact", "bob", "n")
    assert saves == 0
    book.get_contact("Bob")
    _, saves = run("delete-contact", "bob", "y")
    assert saves == 1
    with pytest.raises(ValueError):
        book.get_contact("Bob")


def test_find_handler(run):
    fake, saves = run("find-contact", "name", "ann")
    assert [c.name for c in fake.shown] == ["Anna", "Joann"]
    assert saves == 0
    fake, _ = run("find-contact", "phone", "abc")
    assert fake.messages[0][0] == "error"


def test_birthdays_handler_passes_same_today_to_ui(run, book):
    book.add_contact("Today", birthday=date.today().replace(year=2000))
    fake, saves = run("birthdays", "0", "")
    assert fake.today == date.today()
    assert "Today" in [c.name for c, _ in fake.shown]
    assert all(day == fake.today for _, day in fake.shown)
    assert saves == 0


def test_find_handler_no_results_is_info(run):
    fake, _ = run("find-contact", "name", "zzz")
    assert fake.messages == [("info", "No contacts found.")]


def test_delete_handler_cancel_is_info(run):
    fake, _ = run("delete-contact", "bob", "n")
    assert fake.messages == [("info", "Deletion cancelled.")]


def test_birthdays_handler_validates_input(run):
    fake, _ = run("birthdays", "-1")
    assert fake.messages[0][0] == "error"
    fake, _ = run("birthdays", "5", "weekly")
    assert fake.messages[0][0] == "error"


def test_save_error_propagates_without_success(monkeypatch, book):
    # Stand-in for storage.SaveError(OSError): handlers must not catch it.
    class FakeSaveError(OSError):
        pass

    def failing_save():
        raise FakeSaveError("disk full")

    fake = FakeUI(["Carl", "", "", "", ""])
    monkeypatch.setattr(contact_commands, "ui", fake)
    handlers = contact_commands.get_handlers(book, failing_save)
    with pytest.raises(FakeSaveError):
        handlers["add-contact"]()
    assert ("ok", "Contact 'Carl' added.") not in fake.messages
    # The valid change stays in memory; CLI offers retry-save.
    assert book.get_contact("Carl").name == "Carl"


# ---------- AB-01 clarifications (review 29.11) ----------


def test_birthday_strict_input_stored_as_iso():
    contact = Contact("Anna", birthday=" 01.02.2000 ")
    assert contact.birthday == date(2000, 2, 1)
    assert contact.to_dict()["birthday"] == "2000-02-01"


# ---------- BUG-02: DD.MM.YYYY (zeros optional) and a minimal year ----------


@pytest.mark.parametrize("value", ["1.2.1990", "01.2.1990", "1.02.1990"])
def test_birthday_leading_zeros_optional(value):
    contact = Contact("Anna", birthday=value)
    assert contact.birthday == date(1990, 2, 1)
    assert contact.to_dict()["birthday"] == "1990-02-01"


@pytest.mark.parametrize(
    "value", ["01.02.90", "1.2.90", "01-02-1990", "1990-02-01", "01.02.19900"]
)
def test_birthday_other_formats_invalid(value):
    with pytest.raises(ValueError, match="DD.MM.YYYY"):
        Birthday(value)


@pytest.mark.parametrize("value", ["01.01.0001", "31.12.1899", "05.03.1090"])
def test_birthday_year_too_early(value):
    with pytest.raises(ValueError, match="1900 or later"):
        Birthday(value)


def test_birthday_min_year_accepted():
    assert Birthday("01.01.1900").value == date(1900, 1, 1)


def test_load_rejects_too_early_birthday():
    with pytest.raises(ValueError, match="1900 or later"):
        AddressBook.from_dict([{"name": "A", "birthday": "0001-01-01"}])


def test_add_handler_reprompts_bad_birthday(run, book):
    fake, saves = run(
        "add-contact", "Carl", "", "", "", "01.01.1899", "1.2.1990"
    )
    assert saves == 1
    assert book.get_contact("Carl").birthday == date(1990, 2, 1)
    assert any("1900 or later" in text for kind, text in fake.messages)


def test_load_reads_strict_iso_birthday():
    data = [{"name": "Anna", "birthday": "2000-02-01"}]
    book = AddressBook.from_dict(data)
    assert book.get_contact("Anna").birthday == date(2000, 2, 1)


def test_phone_and_email_edges_trimmed_on_add_edit_load(book):
    contact = book.add_contact(
        "Carl", phone=" 0501234567 ", email=" c@ex.com "
    )
    assert (contact.phone, contact.email) == ("0501234567", "c@ex.com")
    book.update_contact("Carl", phone="  0679990000\t")
    assert book.get_contact("Carl").phone == "0679990000"
    loaded = AddressBook.from_dict(
        [{"name": "Dan", "phone": " 0501112233 ", "email": " d@ex.com"}]
    )
    assert loaded.get_contact("Dan").phone == "0501112233"
    assert loaded.get_contact("Dan").email == "d@ex.com"


@pytest.mark.parametrize("phone", ["050 1234567", "0501234567 x"])
def test_phone_inner_spaces_still_invalid(phone):
    with pytest.raises(ValueError):
        Phone(phone)


# ---------- BUG-01: edit with the same values does not save ----------


@pytest.mark.parametrize(
    "answers",
    [
        # name, address, phone, email, birthday
        ("Anna", "", "", "", ""),
        (" Anna ", " Kyiv, Khreshchatyk 1 ", "0501234567", "", "01.12.1990"),
        ("", "", "", " anna@example.com ", ""),
    ],
)
def test_edit_same_values_is_nothing_changed(run, book, answers):
    before = book.to_dict()
    fake, saves = run("edit-contact", "anna", *answers)
    assert saves == 0
    assert fake.messages[-1] == ("info", "Nothing changed.")
    assert book.to_dict() == before


def test_edit_clearing_empty_field_is_nothing_changed(run, book):
    fake, saves = run("edit-contact", "bob", "", "-", "-", "-", "-")
    assert saves == 0
    assert fake.messages[-1] == ("info", "Nothing changed.")


def test_edit_name_case_change_is_saved(run, book):
    fake, saves = run("edit-contact", "anna", "ANNA", "", "", "", "")
    assert saves == 1
    assert book.get_contact("anna").name == "ANNA"
    assert fake.messages[-1] == ("ok", "Contact 'ANNA' updated.")


def test_edit_one_real_change_among_same_values_is_saved(run, book):
    fake, saves = run(
        "edit-contact", "anna", "Anna", "", "0670000000", "", "01.12.1990"
    )
    assert saves == 1
    assert book.get_contact("Anna").phone == "0670000000"
