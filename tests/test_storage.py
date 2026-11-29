"""Tests for JSON load/save (ST-01). All files live in pytest's tmp_path."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import main
from assistant import cli, storage
from assistant.notes import NoteBook

EMPTY = {"schema_version": 1, "contacts": [], "notes": []}


def sample_data() -> dict:
    """Synthetic data with every kind of value the books store."""
    return {
        "schema_version": 1,
        "contacts": [
            {
                "name": "Олена Тест",
                "address": "Київ, вул. Хрещатик 1",
                "phone": "0501234567",
                "email": "olena@example.com",
                "birthday": "1990-02-28",
            },
            {
                "name": "Bob",
                "address": None,
                "phone": None,
                "email": None,
                "birthday": None,
            },
        ],
        "notes": [
            {
                "id": "6f1c1f9e-0000-4000-8000-000000000001",
                "text": "Купити подарунок",
                "tags": ["home", "urgent"],
            },
            {
                "id": "6f1c1f9e-0000-4000-8000-000000000002",
                "text": "No tags here",
                "tags": [],
            },
        ],
    }


@pytest.fixture
def data_path(tmp_path: Path) -> Path:
    """Same layout as the real ~/.personal_assistant/data.json."""
    return tmp_path / ".personal_assistant" / "data.json"


# AC1: missing file -> empty books; the folder appears only on save.


def test_missing_file_returns_empty_books(data_path):
    assert storage.load_data(data_path) == EMPTY
    assert not data_path.parent.exists()


def test_save_creates_missing_folder(data_path):
    storage.save_data(EMPTY, data_path)
    assert data_path.is_file()


# AC2 + AC5: both collections survive a round trip.


def test_round_trip_keeps_both_collections(data_path):
    data = sample_data()
    storage.save_data(data, data_path)
    assert storage.load_data(data_path) == data


# AC3: readable UTF-8, phone keeps its leading zero.


def test_file_is_readable_utf8_with_iso_dates_and_text_phone(data_path):
    storage.save_data(sample_data(), data_path)
    text = data_path.read_text(encoding="utf-8")
    assert "Олена Тест" in text
    assert '"phone": "0501234567"' in text
    assert '"birthday": "1990-02-28"' in text
    assert '"tags": [' in text


# AC4: temp file in the same folder + replace.


def test_save_overwrites_and_leaves_no_temp_files(data_path):
    storage.save_data(EMPTY, data_path)
    storage.save_data(sample_data(), data_path)
    assert storage.load_data(data_path) == sample_data()
    assert [p.name for p in data_path.parent.iterdir()] == ["data.json"]


def test_temp_file_is_written_next_to_data_file(data_path, monkeypatch):
    sources = []
    real_replace = os.replace

    def spy_replace(src, dst):
        sources.append(Path(src))
        real_replace(src, dst)

    monkeypatch.setattr(os, "replace", spy_replace)
    storage.save_data(EMPTY, data_path)
    assert sources[0].parent == data_path.parent


def test_failed_replace_keeps_previous_file(data_path, monkeypatch):
    storage.save_data(sample_data(), data_path)
    before = data_path.read_bytes()

    def broken_replace(src, dst):
        raise OSError("Synthetic replace failure")

    monkeypatch.setattr(os, "replace", broken_replace)
    with pytest.raises(OSError):
        storage.save_data(EMPTY, data_path)

    assert data_path.read_bytes() == before
    assert [p.name for p in data_path.parent.iterdir()] == ["data.json"]


def test_unserializable_value_leaves_previous_file(data_path):
    storage.save_data(EMPTY, data_path)
    before = data_path.read_bytes()
    with pytest.raises(TypeError):
        storage.save_data({**EMPTY, "contacts": [object()]}, data_path)
    assert data_path.read_bytes() == before


def test_unencodable_text_leaves_no_temp_file(data_path):
    storage.save_data(EMPTY, data_path)
    before = data_path.read_bytes()
    broken = {**EMPTY, "notes": [{"id": "1", "text": "\ud800", "tags": []}]}
    with pytest.raises(UnicodeEncodeError):
        storage.save_data(broken, data_path)
    assert data_path.read_bytes() == before
    assert [p.name for p in data_path.parent.iterdir()] == ["data.json"]


def test_data_files_are_ignored_by_git():
    root = Path(main.__file__).resolve().parent
    ignored = (root / ".gitignore").read_text().splitlines()
    assert ".personal_assistant/" in ignored
    assert "data.json" in ignored


# A damaged or foreign file is an error and is never overwritten.


@pytest.mark.parametrize(
    "content",
    [
        "{not json",
        "[]",
        '{"schema_version": 2, "contacts": [], "notes": []}',
        '{"schema_version": true, "contacts": [], "notes": []}',
        '{"schema_version": 1.0, "contacts": [], "notes": []}',
        '{"schema_version": "1", "contacts": [], "notes": []}',
        '{"contacts": [], "notes": []}',
        '{"schema_version": 1, "contacts": {}, "notes": []}',
        '{"schema_version": 1, "contacts": []}',
        '{"schema_version": 1, "contacts": [], "notes": [], "extra": 1}',
        '{"schema_version": 1, "contacts": [], "notes": [], "\\ud800": 1}',
        '{"schema_version": 1, "contacts": [{"name": "\\ud800"}], '
        '"notes": []}',
        '{"schema_version": 1, "contacts": [], "notes": [5]}',
    ],
)
def test_invalid_file_raises_value_error(data_path, content):
    data_path.parent.mkdir()
    data_path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        storage.load_data(data_path)
    assert data_path.read_text(encoding="utf-8") == content


def test_non_utf8_file_raises_value_error(data_path):
    data_path.parent.mkdir()
    data_path.write_bytes(b"\xff\xfe\x00broken")
    with pytest.raises(ValueError):
        storage.load_data(data_path)


# AC5: restart after create / update / delete.


def test_restart_after_create_update_delete(data_path):
    data = storage.load_data(data_path)

    data["contacts"].append(sample_data()["contacts"][0])
    data["notes"].append(sample_data()["notes"][0])
    storage.save_data(data, data_path)
    data = storage.load_data(data_path)
    assert data["contacts"][0]["phone"] == "0501234567"
    assert data["notes"][0]["tags"] == ["home", "urgent"]

    data["contacts"][0]["email"] = "new@example.com"
    data["notes"][0]["tags"].append("work")
    storage.save_data(data, data_path)
    data = storage.load_data(data_path)
    assert data["contacts"][0]["email"] == "new@example.com"
    assert data["notes"][0]["tags"] == ["home", "urgent", "work"]

    data["contacts"].clear()
    data["notes"].clear()
    storage.save_data(data, data_path)
    assert storage.load_data(data_path) == EMPTY


# main.py: real save through the callback, corrupt file at startup.


def test_main_callback_writes_real_file(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    path = tmp_path / ".personal_assistant" / "data.json"

    def run(book, notes, on_change, *, has_unsaved_changes):
        on_change()
        assert not has_unsaved_changes()

    monkeypatch.setattr(cli, "run", run)
    main.main()
    assert json.loads(path.read_text(encoding="utf-8")) == EMPTY


@pytest.mark.parametrize(
    "content",
    [
        "{not json",
        '{"schema_version": true, "contacts": [], "notes": [], "x": 1}',
        '{"schema_version": 1.0, "contacts": [], "notes": [], "x": 1}',
    ],
)
def test_main_does_not_start_or_overwrite_on_invalid_file(
    monkeypatch, tmp_path, content
):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    path = tmp_path / ".personal_assistant" / "data.json"
    path.parent.mkdir()
    path.write_text(content, encoding="utf-8")
    monkeypatch.setattr(
        cli, "run", lambda *args, **kwargs: pytest.fail("CLI started")
    )

    main.main()

    assert path.read_text(encoding="utf-8") == content


# AC5 end to end: every operation runs in a separate application start.

ROOT = Path(main.__file__).resolve().parent


def run_app(home: Path, commands: str, **env: str) -> str:
    """Start main.py as a user would, with home pointed at tmp_path."""
    result = subprocess.run(
        [sys.executable, str(ROOT / "main.py")],
        cwd=home,
        env={"HOME": str(home), "USERPROFILE": str(home), **env},
        input=commands,
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    assert result.stderr == ""
    return result.stdout


def test_contact_survives_restart_after_create_update_delete(tmp_path):
    path = tmp_path / ".personal_assistant" / "data.json"

    output = run_app(
        tmp_path,
        "add-contact\nOlena\nKyiv\n0501234567\nolena@example.com\n"
        "30.11.1990\nexit\n",
    )
    assert "added" in output
    saved = storage.load_data(path)["contacts"]
    assert saved == [
        {
            "name": "Olena",
            "address": "Kyiv",
            "phone": "0501234567",
            "email": "olena@example.com",
            "birthday": "1990-11-30",
        }
    ]

    # The second start can only edit Olena if she was loaded from disk.
    output = run_app(
        tmp_path,
        "edit-contact\nOlena\nHanna\n-\n\nnew@example.com\n\nexit\n",
    )
    assert "updated" in output
    saved = storage.load_data(path)["contacts"]
    assert saved == [
        {
            "name": "Hanna",
            "address": None,
            "phone": "0501234567",
            "email": "new@example.com",
            "birthday": "1990-11-30",
        }
    ]

    output = run_app(tmp_path, "delete-contact\nHanna\ny\nexit\n")
    assert "deleted" in output
    assert storage.load_data(path) == EMPTY

    output = run_app(tmp_path, "list-contacts\nexit\n")
    assert "empty" in output.lower()


# ST-02: damaged data at startup is reported and never overwritten.

ANNA = {
    "name": "Anna",
    "address": None,
    "phone": "0501234567",
    "email": None,
    "birthday": None,
}


NOTE_RECORD = {
    "id": "6f1c1f9e-0000-4000-8000-000000000003",
    "text": "Hi",
    "tags": [],
}


def write_data(path: Path, contacts: list) -> bytes:
    """Write a data file by hand, bypassing save_data validation."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"schema_version": 1, "contacts": contacts, "notes": []}
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path.read_bytes()


@pytest.mark.parametrize(
    "contacts",
    [
        [123],
        ["Anna"],
        [{"phone": "0501234567"}],
        [{**ANNA, "phone": "123"}],
        [{**ANNA, "phone": 501234567}],
        [{**ANNA, "birthday": "31.12.2000"}],
        [ANNA, {**ANNA, "name": "anna"}],
        [{**ANNA, "nickname": "Ann"}],
    ],
)
def test_invalid_record_stops_start_and_keeps_file(tmp_path, contacts):
    path = tmp_path / ".personal_assistant" / "data.json"
    before = write_data(path, contacts)

    output = run_app(tmp_path, "exit\n")

    assert "Could not load data" in output
    assert f"The data file was not changed: {path}" in output
    assert "Commands:" not in output
    assert path.read_bytes() == before


@pytest.mark.parametrize(
    ("key", "record", "message"),
    [
        ("contacts", {**ANNA, "nickname": "Ann"}, "Contact 1 has unknown"),
        ("notes", {**NOTE_RECORD, "pinned": True}, "Note 1 has unknown"),
    ],
)
def test_unknown_record_field_is_rejected_not_dropped(
    data_path, key, record, message
):
    data = {"schema_version": 1, "contacts": [], "notes": []}
    data[key] = [record]
    data_path.parent.mkdir()
    data_path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        storage.load_data(data_path)


@pytest.mark.parametrize(
    "content",
    [
        '{"schema_version": 1, "contacts": [], "notes": [], "\\ud800": 1}',
        '{"schema_version": 1, "contacts": [], "notes": [], "a\\nb": 1}',
        '{"schema_version": 1, "contacts": '
        '[{"name": "\\ud800", "address": null}], "notes": []}',
    ],
)
def test_unprintable_text_in_file_is_reported_without_crash(tmp_path, content):
    path = tmp_path / ".personal_assistant" / "data.json"
    path.parent.mkdir()
    path.write_text(content, encoding="utf-8")

    output = run_app(tmp_path, "exit\n")  # fails on any traceback

    assert "Could not load data" in output
    assert "Commands:" not in output
    assert path.read_text(encoding="utf-8") == content


def test_unknown_keys_are_escaped_in_the_message(data_path):
    data_path.parent.mkdir()
    data_path.write_text(
        '{"schema_version": 1, "contacts": [], "notes": [], "a\\nb": 1}',
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as error:
        storage.load_data(data_path)

    assert str(error.value) == "Data file has unknown keys: 'a\\nb'"


DUPLICATE_CONTACTS = (
    '{"schema_version": 1, "contacts": [{"name": "A"}], "notes": [], '
    '"contacts": [{"name": "B"}]}'
)
DUPLICATE_FIELD = (
    '{"schema_version": 1, "contacts": [{"name": "A", "name": "B"}], '
    '"notes": []}'
)


@pytest.mark.parametrize(
    ("content", "key"),
    [(DUPLICATE_CONTACTS, "contacts"), (DUPLICATE_FIELD, "name")],
)
def test_duplicate_keys_stop_start_and_keep_file(tmp_path, content, key):
    path = tmp_path / ".personal_assistant" / "data.json"
    path.parent.mkdir()
    path.write_text(content, encoding="utf-8")

    output = run_app(tmp_path, "exit\n")

    assert f"Data file has a duplicate key: '{key}'" in output
    assert "Commands:" not in output
    assert path.read_text(encoding="utf-8") == content


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (
            '{"schema_version": 1, "contacts": [], "notes": [], "ключ": 1}',
            "unknown keys: '\\u043a\\u043b\\u044e\\u0447'",
        ),
        (
            '{"schema_version": "один", "contacts": [], "notes": []}',
            "schema version: '\\u043e\\u0434\\u0438\\u043d'",
        ),
        (
            '{"schema_version": 1, "contacts": [], "notes": [], '
            '"ключ": 1, "ключ": 2}',
            "duplicate key: '\\u043a\\u043b\\u044e\\u0447'",
        ),
    ],
)
def test_messages_print_on_a_non_utf8_terminal(tmp_path, content, message):
    path = tmp_path / ".personal_assistant" / "data.json"
    path.parent.mkdir()
    path.write_text(content, encoding="utf-8")

    output = run_app(tmp_path, "exit\n", PYTHONIOENCODING="cp1252")

    assert message in output
    assert path.read_text(encoding="utf-8") == content


def test_deeply_nested_file_is_reported_without_crash(tmp_path):
    path = tmp_path / ".personal_assistant" / "data.json"
    path.parent.mkdir()
    content = "[" * 100_000 + "]" * 100_000
    path.write_text(content, encoding="utf-8")

    output = run_app(tmp_path, "exit\n")  # fails on any traceback

    # The exact reason depends on the Python version's JSON decoder.
    assert "Could not load data" in output
    assert "Commands:" not in output
    assert path.read_text(encoding="utf-8") == content


def test_recursion_error_while_parsing_becomes_value_error(
    data_path, monkeypatch
):
    data_path.parent.mkdir()
    data_path.write_text("[]", encoding="utf-8")

    def too_deep(*args, **kwargs):
        raise RecursionError("maximum recursion depth exceeded")

    monkeypatch.setattr(storage.json, "loads", too_deep)
    with pytest.raises(ValueError, match="nested too deeply"):
        storage.load_data(data_path)


def test_unreadable_data_path_stops_start(tmp_path):
    path = tmp_path / ".personal_assistant" / "data.json"
    path.mkdir(parents=True)

    output = run_app(tmp_path, "exit\n")

    assert "Could not load data" in output
    assert "Commands:" not in output
    assert path.is_dir()


# ST-02: a failed write never damages the previous file.


def test_failed_write_keeps_previous_file(data_path, monkeypatch):
    storage.save_data(sample_data(), data_path)
    before = data_path.read_bytes()

    def broken_fsync(fd):
        raise OSError("No space left on device (test)")

    monkeypatch.setattr(os, "fsync", broken_fsync)
    with pytest.raises(OSError):
        storage.save_data(EMPTY, data_path)

    assert data_path.read_bytes() == before
    assert [p.name for p in data_path.parent.iterdir()] == ["data.json"]


def test_folder_that_cannot_be_created_raises_os_error(tmp_path):
    blocker = tmp_path / ".personal_assistant"
    blocker.write_text("not a folder", encoding="utf-8")

    with pytest.raises(OSError):
        storage.save_data(EMPTY, blocker / "data.json")

    assert blocker.read_text(encoding="utf-8") == "not a folder"


# ST-02 end to end: real storage, only os.replace is broken on demand.

BREAK, FIX = "<break disk>", "<fix disk>"
NOTE = {"id": "6f1c1f9e-0000-4000-8000-000000000001", "text": "Hi", "tags": []}


def run_session(monkeypatch, tmp_path, *steps):
    """Run main.main() with scripted input; return the printed output.

    BREAK / FIX switch os.replace failures, callables run checks between
    commands, and the end of the script behaves like EOF (Ctrl+D).
    """
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    disk = {"broken": False}
    real_replace = os.replace

    def replace(src, dst):
        if disk["broken"]:
            raise OSError("Disk unavailable (test)")
        real_replace(src, dst)

    monkeypatch.setattr(os, "replace", replace)
    script = iter(steps)

    def read(label):
        for step in script:
            if step in (BREAK, FIX):
                disk["broken"] = step == BREAK
            elif callable(step) and not isinstance(step, type):
                step()
            elif isinstance(step, type) and issubclass(step, BaseException):
                raise step
            else:
                return step
        raise EOFError

    monkeypatch.setattr("builtins.input", read)
    main.main()


def stored(tmp_path: Path) -> dict:
    return storage.load_data(tmp_path / ".personal_assistant" / "data.json")


def names_on_disk(tmp_path: Path) -> list[str]:
    return [contact["name"] for contact in stored(tmp_path)["contacts"]]


def only_data_file(tmp_path: Path) -> bool:
    folder = tmp_path / ".personal_assistant"
    return [p.name for p in folder.iterdir()] == ["data.json"]


ADD_BOB = ("add-contact", "Bob", "", "", "", "")
ADD_EVE = ("add-contact", "Eve", "", "", "", "")


def test_failed_save_then_retry_and_next_save_keep_both_books(
    monkeypatch, capsys, tmp_path
):
    storage.save_data(
        {"schema_version": 1, "contacts": [ANNA], "notes": []},
        tmp_path / ".personal_assistant" / "data.json",
    )
    monkeypatch.setattr(NoteBook, "to_dict", lambda notes: [NOTE])

    def previous_file_kept():
        assert names_on_disk(tmp_path) == ["Anna"]
        assert only_data_file(tmp_path)

    run_session(
        monkeypatch,
        tmp_path,
        BREAK,
        *ADD_BOB,
        previous_file_kept,
        "retry-save",
        previous_file_kept,
        FIX,
        "retry-save",
        *ADD_EVE,
        "exit",
    )

    output = capsys.readouterr().out
    assert output.count("Error: Save failed: Disk unavailable (test)") == 2
    assert "Changes are still in memory. Type retry-save" in output
    assert "Contact 'Bob' added." not in output
    assert output.count("Changes saved.") == 1
    assert "Contact 'Eve' added." in output
    assert "Exit without saving" not in output
    assert names_on_disk(tmp_path) == ["Anna", "Bob", "Eve"]
    assert stored(tmp_path)["notes"] == [NOTE]
    assert only_data_file(tmp_path)


@pytest.mark.parametrize("leave", ["exit", KeyboardInterrupt])
def test_unsaved_changes_are_not_hidden_on_exit(
    monkeypatch, capsys, tmp_path, leave
):
    run_session(monkeypatch, tmp_path, BREAK, *ADD_BOB, leave, "n", leave, "y")

    output = capsys.readouterr().out
    assert output.count("There are unsaved changes.") == 2
    assert not (tmp_path / ".personal_assistant" / "data.json").exists()


def test_unsaved_changes_are_reported_when_input_ends(
    monkeypatch, capsys, tmp_path
):
    run_session(monkeypatch, tmp_path, BREAK, *ADD_BOB)

    assert "Unsaved changes will be lost." in capsys.readouterr().out


# ST-02: no output crashes on a terminal that is not UTF-8.

OLENA = {**ANNA, "name": "Олена"}
OLENA_ESCAPED = "\\u041e\\u043b\\u0435\\u043d\\u0430"


def test_cyrillic_data_prints_on_non_utf8_terminal(tmp_path):
    storage.save_data(
        {"schema_version": 1, "contacts": [OLENA], "notes": []},
        tmp_path / ".personal_assistant" / "data.json",
    )

    output = run_app(
        tmp_path, "list-contacts\nexit\n", PYTHONIOENCODING="cp1252"
    )

    assert OLENA_ESCAPED in output
    assert "charmap" not in output


def test_cyrillic_data_prints_as_is_on_utf8_terminal(tmp_path):
    storage.save_data(
        {"schema_version": 1, "contacts": [OLENA], "notes": []},
        tmp_path / ".personal_assistant" / "data.json",
    )

    output = run_app(
        tmp_path, "list-contacts\nexit\n", PYTHONIOENCODING="utf-8"
    )

    assert "Олена" in output


def test_model_load_error_prints_on_non_utf8_terminal(tmp_path):
    path = tmp_path / ".personal_assistant" / "data.json"
    before = write_data(path, [OLENA, OLENA])

    output = run_app(tmp_path, "exit\n", PYTHONIOENCODING="cp1252")

    assert f"Duplicate contact '{OLENA_ESCAPED}'" in output
    assert path.read_bytes() == before


def test_cyrillic_home_path_prints_on_non_utf8_terminal(tmp_path):
    home = tmp_path / "Олена"
    path = home / ".personal_assistant" / "data.json"
    path.parent.mkdir(parents=True)
    path.write_text("{broken", encoding="utf-8")

    output = run_app(home, "exit\n", PYTHONIOENCODING="cp1252")

    assert "Could not load data" in output
    assert OLENA_ESCAPED in output  # the escaped home folder name
    assert path.read_text(encoding="utf-8") == "{broken"
