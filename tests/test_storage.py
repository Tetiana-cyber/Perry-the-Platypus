"""Tests for JSON load/save (ST-01). All files live in pytest's tmp_path."""

import json
import os
from pathlib import Path

import pytest

import main
from assistant import cli, storage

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
        '{"contacts": [], "notes": []}',
        '{"schema_version": 1, "contacts": {}, "notes": []}',
        '{"schema_version": 1, "contacts": []}',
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


def test_main_does_not_start_or_overwrite_on_corrupt_file(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    path = tmp_path / ".personal_assistant" / "data.json"
    path.parent.mkdir()
    path.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(
        cli, "run", lambda *args, **kwargs: pytest.fail("CLI started")
    )

    main.main()

    assert path.read_text(encoding="utf-8") == "{not json"
