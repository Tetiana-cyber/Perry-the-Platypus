"""Run the integrated assistant end to end, as a user would."""

import os
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

from assistant import storage

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_COMMANDS = {
    "add-contact",
    "list-contacts",
    "edit-contact",
    "delete-contact",
    "find-contact",
    "birthdays",
    "add-note",
    "list-notes",
    "edit-note",
    "delete-note",
    "find-note",
    "add-tag",
    "find-tag",
    "sort-notes",
    "help",
    "retry-save",
    "exit",
    "close",
}


def run_app(home: Path, *lines: str) -> str:
    """Start a new main.py process with home pointed at tmp_path."""
    env = {
        **os.environ,
        "HOME": str(home),
        "USERPROFILE": str(home),
        "PYTHONIOENCODING": "utf-8",
    }
    result = subprocess.run(
        [sys.executable, str(ROOT / "main.py")],
        cwd=home,
        env=env,
        input="".join(f"{line}\n" for line in lines),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
        check=True,
    )
    assert result.stderr == ""
    return result.stdout


def saved_data(home: Path) -> dict:
    return storage.load_data(home / ".personal_assistant" / "data.json")


def upcoming_birthday() -> date:
    """Return a birthday a few days ahead that exists in every year."""
    day = date.today() + timedelta(days=3)
    if (day.month, day.day) == (2, 29):
        day += timedelta(days=1)
    return day.replace(year=1990)


def test_help_lists_every_required_command(tmp_path):
    output = run_app(tmp_path, "help", "exit")

    startup, help_menu = output.split("Commands:\n")[1:]
    for menu in (startup, help_menu):
        names = {line.strip() for line in menu.split("Command: ")[0].split()}
        assert REQUIRED_COMMANDS <= names


def test_contact_and_note_survive_restart(tmp_path):
    output = run_app(
        tmp_path,
        "add-contact",
        "Олена",
        "Київ",
        "0501234567",
        "olena@example.com",
        "",
        "add-note",
        "Купити квитки",
        "list-contacts",
        "list-notes",
        "exit",
    )

    assert "Contact 'Олена' added." in output
    assert "Купити квитки" in output

    output = run_app(tmp_path, "list-contacts", "list-notes", "exit")

    assert "Олена\n  Address: Київ\n  Phone: 0501234567" in output
    assert "Купити квитки" in output
    data = saved_data(tmp_path)
    assert [contact["name"] for contact in data["contacts"]] == ["Олена"]
    assert [note["text"] for note in data["notes"]] == ["Купити квитки"]


def test_full_scope_smoke_across_restarts(tmp_path):
    birthday = upcoming_birthday()

    output = run_app(
        tmp_path,
        "add-contact",
        "Anna Bell",
        "Valletta",
        "12345",
        "0501234567",
        "not-an-email",
        "anna@example.com",
        "31.02.1990",
        f"{birthday:%d.%m.%Y}",
        "add-contact",
        "Bob",
        "",
        "0507654321",
        "",
        "",
        "add-note",
        "Плани на зиму",
        "add-note",
        "Second note",
        "exit",
    )

    assert "Error: Phone must contain exactly 10 digits" in output
    assert "Error: Invalid email" in output
    assert "Error: Birthday must be a real date" in output
    assert "Contact 'Bob' added." in output
    first, second = (note["id"] for note in saved_data(tmp_path)["notes"])

    output = run_app(
        tmp_path,
        "edit-contact",
        "Anna Bell",
        "Anna Smith",
        "",
        "",
        "",
        "",
        "edit-note",
        first,
        "Плани на весну",
        "add-tag",
        first,
        " Work, Подорожі ",
        "add-tag",
        second,
        "work",
        "find-contact",
        "name",
        "smith",
        "find-note",
        "весну",
        "find-tag",
        "WORK",
        "sort-notes",
        "подорожі, work",
        "birthdays",
        "7",
        "upcoming",
        "add-contct",
        "exit",
    )

    assert "Contact 'Anna Smith' updated." in output
    assert f"Note '{first}' updated." in output
    assert f"Tags updated for note '{second}'." in output
    assert "Anna Smith\n  Address: Valletta" in output
    assert "Tags: work, подорожі" in output
    ranking = output.split("Priority tags (comma-separated): ")[1]
    assert ranking.index(first) < ranking.index(second)
    assert f"Anna Smith: {birthday:%d.%m}." in output
    assert "Did you mean 'add-contact'?" in output

    output = run_app(
        tmp_path,
        "delete-contact",
        "Bob",
        "y",
        "delete-note",
        second,
        "y",
        "exit",
    )

    assert "Contact 'Bob' deleted." in output
    assert f"Note '{second}' deleted." in output

    output = run_app(tmp_path, "list-contacts", "list-notes", "exit")

    assert "Bob" not in output
    assert "Second note" not in output
    data = saved_data(tmp_path)
    assert data["contacts"] == [
        {
            "name": "Anna Smith",
            "address": "Valletta",
            "phone": "0501234567",
            "email": "anna@example.com",
            "birthday": birthday.isoformat(),
        }
    ]
    assert data["notes"] == [
        {"id": first, "text": "Плани на весну", "tags": ["work", "подорожі"]}
    ]
