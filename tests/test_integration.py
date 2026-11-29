"""Run the integrated assistant end to end, as a user would."""

import os
import re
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


def run_app(home: Path, *lines: str) -> list[str]:
    """Start a new main.py process and split its output by command.

    Item 0 is the startup menu, item N is the output of the N-th command
    typed. Prompts inside a command stay in that command's item.
    """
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
    return result.stdout.split("Command: ")


def saved_data(home: Path) -> dict:
    return storage.load_data(home / ".personal_assistant" / "data.json")


def note_ids(output: str) -> list[str]:
    return re.findall(r"\bNote ([0-9a-f-]{36})\n", output)


def birthday_in(days: int) -> tuple[date, date]:
    """Return a birth date and its celebration exactly `days` from today.

    The birth year 1992 is a leap year, so 29.02 is still a valid date.
    """
    celebration = date.today() + timedelta(days=days)
    return date(1992, celebration.month, celebration.day), celebration


def test_help_lists_every_required_command(tmp_path):
    startup, help_menu, _ = run_app(tmp_path, "help", "exit")

    for menu in (startup, help_menu):
        assert REQUIRED_COMMANDS <= set(menu.split())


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

    (note_id,) = (note["id"] for note in saved_data(tmp_path)["notes"])
    contact = "Олена\n  Address: Київ\n  Phone: 0501234567"
    assert "Contact 'Олена' added." in output[1]
    assert f"Note '{note_id}' added." in output[2]
    assert contact in output[3]
    assert f"Note {note_id}\nКупити квитки" in output[4]

    output = run_app(tmp_path, "list-contacts", "list-notes", "exit")

    assert contact in output[1]
    assert f"Note {note_id}\nКупити квитки" in output[2]
    data = saved_data(tmp_path)
    assert [item["name"] for item in data["contacts"]] == ["Олена"]
    assert [item["text"] for item in data["notes"]] == ["Купити квитки"]


def test_full_scope_smoke_across_restarts(tmp_path):
    anna_birthday, anna_party = birthday_in(3)
    bob_birthday, bob_party = birthday_in(1)

    # Run 1: validation re-prompts, then two contacts and four notes.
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
        f"{anna_birthday:%d.%m.%Y}",
        "add-contact",
        "Bob",
        "",
        "0507654321",
        "",
        f"{bob_birthday:%d.%m.%Y}",
        "add-note",
        "Купити хліб",
        "add-note",
        "Плани на зиму",
        "add-note",
        "Без тегів",
        "add-note",
        "Ще одна",
        "exit",
    )

    assert "Error: Phone must contain exactly 10 digits" in output[1]
    assert "Error: Invalid email" in output[1]
    assert "Error: Birthday must be a real date" in output[1]
    assert "Contact 'Anna Bell' added." in output[1]
    assert "Contact 'Bob' added." in output[2]
    bread, winter, untagged, another = (
        note["id"] for note in saved_data(tmp_path)["notes"]
    )

    # Run 2: rename a contact and tag notes; add-tag is the last change.
    output = run_app(
        tmp_path,
        "edit-contact",
        "Anna Bell",
        "Anna Smith",
        "",
        "",
        "",
        "",
        "add-tag",
        bread,
        "work",
        "add-tag",
        another,
        "WORK",
        "add-tag",
        winter,
        " Work, Подорожі ",
        "exit",
    )

    assert "Contact 'Anna Smith' updated." in output[1]
    assert f"Tags updated for note '{winter}'." in output[4]
    data = saved_data(tmp_path)
    assert [item["name"] for item in data["contacts"]] == ["Anna Smith", "Bob"]
    assert [item["tags"] for item in data["notes"]] == [
        ["work"],
        ["work", "подорожі"],
        [],
        ["work"],
    ]

    # Run 3: read-only commands, each checked on its own output.
    output = run_app(
        tmp_path,
        "find-contact",
        "name",
        "smith",
        "find-contact",
        "phone",
        "0765",
        "find-note",
        "ЗИМУ",
        "find-tag",
        "WORK",
        "sort-notes",
        "подорожі, work",
        "birthdays",
        "3",
        "",
        "birthdays",
        "3",
        "upcoming",
        "add-contct",
        "exit",
    )

    assert "Anna Smith\n  Address: Valletta" in output[1]
    assert "Bob" not in output[1]
    assert "Bob\n  Phone: 0507654321" in output[2]
    assert "Anna" not in output[2]
    assert note_ids(output[3]) == [winter]
    assert "Плани на зиму\n  Tags: work, подорожі" in output[3]
    assert note_ids(output[4]) == [bread, winter, another]
    assert note_ids(output[5]) == [winter, bread, another, untagged]
    anna_line = f"Anna Smith: {anna_party:%d.%m.%Y} (3 days left)"
    bob_line = f"Bob: {bob_party:%d.%m.%Y} (1 day left)"
    assert anna_line in output[6]
    assert "Bob" not in output[6]
    assert f"{bob_line}\n{anna_line}" in output[7]
    assert "Did you mean 'add-contact'?" in output[8]

    # Runs 4–6: each change is the only one in its run, then restart.
    output = run_app(tmp_path, "edit-note", bread, "Купити хліб і сир", "exit")

    assert f"Note '{bread}' updated." in output[1]
    assert saved_data(tmp_path)["notes"][0]["text"] == "Купити хліб і сир"

    output = run_app(tmp_path, "delete-note", untagged, "y", "exit")

    assert f"Note '{untagged}' deleted." in output[1]
    assert untagged not in {
        note["id"] for note in saved_data(tmp_path)["notes"]
    }

    output = run_app(tmp_path, "delete-contact", "Bob", "y", "exit")

    assert "Contact 'Bob' deleted." in output[1]
    assert [item["name"] for item in saved_data(tmp_path)["contacts"]] == [
        "Anna Smith"
    ]

    # Run 7: a fresh process shows exactly the remaining records.
    output = run_app(tmp_path, "list-contacts", "list-notes", "exit")

    assert "Bob" not in output[1]
    assert note_ids(output[2]) == [bread, winter, another]
    data = saved_data(tmp_path)
    assert data["contacts"] == [
        {
            "name": "Anna Smith",
            "address": "Valletta",
            "phone": "0501234567",
            "email": "anna@example.com",
            "birthday": anna_birthday.isoformat(),
        }
    ]
    assert data["notes"] == [
        {"id": bread, "text": "Купити хліб і сир", "tags": ["work"]},
        {"id": winter, "text": "Плани на зиму", "tags": ["work", "подорожі"]},
        {"id": another, "text": "Ще одна", "tags": ["work"]},
    ]
