# Perry-the-Platypus — Personal Assistant

A command-line assistant that keeps your **contacts** and **text notes**
on your own computer. It validates what you type, finds upcoming
birthdays, organises notes with tags and suggests the right command
when you make a typo. Data is saved to a local JSON file and is
restored on the next start.

Built by a team of four as a Neoversity Python project.

## Features

- **Contacts:** name, address, phone, email and birthday; add, list,
  edit, delete, search by name or phone.
- **Validation:** phone, email and birthday are checked when you add,
  edit and load contacts. Wrong input is explained and nothing is
  changed.
- **Birthdays:** who has a birthday exactly in N days, or anywhere
  in the next N days.
- **Notes:** add, list, edit, delete and search by text.
- **Tags:** add tags to notes, find notes by tag, sort notes by tags.
- **Command suggestions:** a mistyped command such as `brithdays`
  gets a hint: `Did you mean 'birthdays'?`. Nothing runs automatically.
- **Persistence:** every successful change is saved at once; data
  survives a restart.

## Requirements

- Python **3.12 or newer**.
- No third-party packages are needed to run the app.
  `pytest` and `ruff` are needed only for tests and linting.

## Installation

The project is a Python package. Installing it adds the `perry`
command, which starts the assistant from any folder.

### macOS / Linux

```bash
git clone https://github.com/Tetiana-cyber/Perry-the-Platypus.git
cd Perry-the-Platypus
python3 --version            # must be 3.12+
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

### Windows (PowerShell)

```powershell
git clone https://github.com/Tetiana-cyber/Perry-the-Platypus.git
cd Perry-the-Platypus
py --version                 # must be 3.12+
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install .
```

If PowerShell blocks `Activate.ps1`, run the commands with
`.venv\Scripts\python.exe` instead of `python` and start the app
with `.venv\Scripts\perry.exe`. You do not need to turn off any
system protection.

### Use `perry` without activating the environment

[pipx](https://pipx.pypa.io/) installs the package into its own
environment and puts `perry` on your `PATH`, so it works in any new
terminal:

```bash
pipx install git+https://github.com/Tetiana-cyber/Perry-the-Platypus.git
```

### For contributors

To run tests and the linter, install the development tools as well:

```bash
python -m pip install -r requirements-dev.txt
python -m pip install -e .
```

With `-e`, the `perry` command uses your working copy, so code
changes apply without reinstalling.

## Run

```bash
perry
```

Run it from any folder while the environment is active. These start
the same app and are handy in a source checkout:

```bash
python -m assistant
python main.py
```

The list of commands is shown once at start. Type `help` to see it
again. Each command asks for its values one by one, so you never have
to remember argument order. Exit with `exit` or `close`.

## Commands

| Command | What it does |
| --- | --- |
| `add-contact` | Add a contact. Only the name is required. |
| `list-contacts` | Show all contacts. |
| `edit-contact` | Change any field, including the name. |
| `delete-contact` | Delete a contact after confirmation. |
| `find-contact` | Search by name or phone (part of the value is enough). |
| `birthdays` | Birthdays in N days (`exact`) or within N days (`upcoming`). |
| `add-note` | Add a text note. |
| `list-notes` | Show all notes with their IDs and tags. |
| `edit-note` | Change the text of a note; ID and tags stay. |
| `delete-note` | Delete a note after confirmation. |
| `find-note` | Search notes by text. |
| `add-tag` | Add one or more comma-separated tags to a note. |
| `find-tag` | Show notes that have a tag. |
| `sort-notes` | Sort notes by how many of the given tags they have. |
| `retry-save` | Try saving again after a failed save. |
| `help` | Show the list of commands. |
| `exit`, `close` | Quit. You are warned if changes are not saved. |

## Examples

Real output of the current version. After each prompt ending with `:`
comes what you type.

### Add a contact (wrong input is asked again)

```text
Command: add-contact
Name: Anna Bell
Address, Enter to skip: Valletta
Phone (10 digits), Enter to skip: 12345
Error: Phone must contain exactly 10 digits, e.g. 0501234567.
Phone (10 digits), Enter to skip: 0501234567
Email, Enter to skip: anna@example.com
Birthday (DD.MM.YYYY), Enter to skip: 01.12.1990
Contact 'Anna Bell' added.
```

### Edit a contact

Press Enter to keep a value, type `-` to clear an optional field.
If nothing really changes, you get `Nothing changed.` and the file is
not rewritten.

```text
Command: edit-contact
Contact name: anna bell
Name [Anna Bell]: Anna Smith
Address [Valletta]:
Phone (10 digits) [0501234567]:
Email [anna@example.com]: -
Birthday (DD.MM.YYYY) [01.12.1990]:
Contact 'Anna Smith' updated.
```

### Search and delete

```text
Command: find-contact
Search by (name/phone): phone
Search text: 050
Anna Smith
  Address: Valletta
  Phone: 0501234567
  Birthday: 01.12.1990
Bob
  Phone: 0507654321
Command: delete-contact
Contact name: Anna Smith
Delete 'Anna Smith'? (y/n): n
Deletion cancelled.
```

```text
Command: delete-contact
Contact name: Anna Smith
Delete 'Anna Smith'? (y/n): y
Contact 'Anna Smith' deleted.
```

### Birthdays

`exact` (default) shows birthdays that fall exactly N days from today.
`upcoming` shows the nearest birthday of each contact from today to
N days ahead. Results are sorted by date, then by name.

```text
Command: birthdays
Days from today: 7
Mode (exact/upcoming), Enter = exact: upcoming
Anna Smith: 01.12.2026 (3 days left)
```

### Notes and tags

```text
Command: add-note
Note text: Plan the winter trip
Note '3588701a-19c1-48a9-87b3-396d377da992' added.
Command: add-tag
Note ID: 3588701a-19c1-48a9-87b3-396d377da992
Tags (comma-separated): Travel, work
Tags updated for note '3588701a-19c1-48a9-87b3-396d377da992'.
Command: find-tag
Tag: WORK
Note 3588701a-19c1-48a9-87b3-396d377da992
Plan the winter trip
  Tags: travel, work
Note be671663-9ff8-4cec-b68a-55ba9c1d66a8
Buy milk
  Tags: work
Command: sort-notes
Priority tags (comma-separated): travel, work
Note 3588701a-19c1-48a9-87b3-396d377da992
Plan the winter trip
  Tags: travel, work
Note be671663-9ff8-4cec-b68a-55ba9c1d66a8
Buy milk
  Tags: work
```

Copy the note ID from `list-notes`. Adding a tag the note already has
prints `No new tags to add.` and saves nothing. `sort-notes` shows notes with more
of the given tags first, then the rest; notes with the same number of
matches keep their original order.

### Search, edit and delete notes

```text
Command: find-note
Search text: winter trip
Note 3588701a-19c1-48a9-87b3-396d377da992
Plan the winter trip
  Tags: travel, work
```

```text
Command: edit-note
Note ID: 3588701a-19c1-48a9-87b3-396d377da992
New note text: Book the winter trip
Note '3588701a-19c1-48a9-87b3-396d377da992' updated.
```

```text
Command: delete-note
Note ID: 3588701a-19c1-48a9-87b3-396d377da992
Delete note '3588701a-19c1-48a9-87b3-396d377da992'? (y/n): y
Note '3588701a-19c1-48a9-87b3-396d377da992' deleted.
```

### Command suggestions

```text
Command: add-contct
Error: Unknown command. Did you mean 'add-contact'?
Command: qwerty
Error: Unknown command. Type help for available commands.
```

## Input rules

| Field | Rule | Valid | Invalid |
| --- | --- | --- | --- |
| Name | Required, unique (case is ignored), spaces inside allowed | `Anna Smith` | empty |
| Address | Optional free text | `Kyiv, Khreshchatyk 1` | — |
| Phone | Optional, exactly 10 digits, no spaces or `+` | `0501234567` | `123`, `+380501234567`, `050 123 4567` |
| Email | Optional, one `@`, a dot in the domain, no spaces | `anna@example.com` | `a@b`, `a@@b.com` |
| Birthday | Optional, a real date from 1900 to today. Use `DD.MM.YYYY`. Leading zeros in the day and month are optional | `05.03.1990`, `1.2.1990` | `31.02.1990`, `01.01.1899`, a future date |
| Note text | Required, not empty | `Buy milk` | spaces only |
| Tags | Comma-separated; case and outer spaces are ignored; no empty tags | `Work, home` | `work,,home` |

Spaces at the start and end of a value are removed.
In `birthdays`, a 29 February birthday is shown on 28 February in
non-leap years.

## Where data is stored

| System | File |
| --- | --- |
| macOS / Linux | `~/.personal_assistant/data.json` |
| Windows | `C:\Users\<you>\.personal_assistant\data.json` |

The folder is created on the first save. The file is UTF-8 JSON:

```json
{
  "schema_version": 1,
  "contacts": [
    {"name": "Anna Smith", "address": "Valletta", "phone": "0501234567",
     "email": null, "birthday": "1990-12-01"}
  ],
  "notes": [
    {"id": "<uuid>", "text": "Plan the winter trip", "tags": ["travel", "work"]}
  ]
}
```

### Backup and errors

- **Backup:** close the assistant and copy `data.json` somewhere safe.
  To restore, copy it back.
- **Safe saving:** data is written to a temporary file first and then
  replaces the old one, so a failed save never damages your data.
- **If saving fails** (for example, the disk is full), you see:

  ```text
  Error: Save failed: [Errno 28] No space left on device
  Changes are still in memory. Type retry-save to save them.
  ```

  Fix the cause and run `retry-save`. On `exit` or `close` you are
  asked `Exit without saving? [y/N]` before unsaved changes are lost.
  With nothing to save, `retry-save` prints `No unsaved changes.`
- **If the file cannot be loaded** (broken JSON, unknown fields,
  invalid values), the assistant does not start and does **not**
  touch the file:

  ```text
  Error: Could not load data: Data file is not valid JSON: /Users/you/.personal_assistant/data.json
  The data file was not changed: /Users/you/.personal_assistant/data.json
  Fix or move this file, then start the assistant again.
  ```

  Fix the file or move it away; without a file you start with empty
  books.

## Tests and code quality

```bash
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

Plain `pytest` works too. Tests use temporary folders, so your own
data file is never touched.

## Project structure

```text
pyproject.toml              package metadata and the `perry` command
main.py                     starts the app from a source checkout
assistant/
  app.py                    startup: load data, connect modules, run CLI
  __main__.py               `python -m assistant`
  contacts.py               contact fields, validation, AddressBook
  contact_commands.py       contact commands
  notes.py                  Note, NoteBook, tags
  note_commands.py          note commands
  storage.py                JSON load/save
  suggestions.py            command suggestions (difflib)
  cli.py                    command loop, help, exit, retry-save
  ui.py                     shared input and output
tests/                      unit and end-to-end tests
```

Fields use inheritance (`Field` → `Name`, `Phone`, `Email`, ...),
`Contact` is composed of fields, `AddressBook` and `NoteBook` hold
the records. Technical rules for contributors are in
[CONTRIBUTING.md](CONTRIBUTING.md).

## Team

Contributions are based on the authors and changes of the merged pull
requests.

| Role | Name | Contribution | Merged PRs |
| --- | --- | --- | --- |
| Scrum&nbsp;Master | Olena H<br>`working-as-intended` | Skeleton and shared contracts (SET-02, CONTRIBUTING), the first `main.py` and the pytest/Ruff setup. Command loop and shared UI (CLI-01), command-suggestion integration (CLI-03), registry checks and save-recovery tests (CLI-02), tag-command integration tests (CLI-04), terminal tables (CLI-05). Fixes after the notes review, final README (DOC-01). Code review of #2, #3, #4, #12, #16, #19; Trello board (ORG-02). | [#1](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/1) [#6](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/6) [#7](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/7) [#8](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/8) [#9](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/9) [#10](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/10) [#11](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/11) [#15](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/15) [#18](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/18) |
| Team&nbsp;Lead | Tetiana<br>`Tetiana-cyber` | Public repository (SET-01). JSON load/save in the user folder and storage tests (ST-01). Data protection on load and save errors, error handling and printable output at startup (ST-02). End-to-end smoke tests (INT-01/02). Installable package with the `perry` command, docstrings for all modules, install instructions (PKG-01). Code review of #6, #8, #9, #10, #11, #17; cross-module QA with bug reports and retests (QA-01). | [#4](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/4) [#12](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/12) [#16](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/16) [#19](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/19) |
| Developer&nbsp;A | Nick<br>`fishriba10-boop` | Contact models and commands with validation, search and birthdays (AB-01–AB-04). Command-suggestion algorithm and tests (CLI-03). Moved modules into the app structure, fixes after the AB-01 review and BUG-01/02. Wrote the main part of this README. Presentation (REL-01). | [#2](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/2) [#3](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/3) [#5](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/5) [#14](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/14) [#17](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/17) |
| Developer&nbsp;B | Tetiana M<br>`coursesmts-hash` | Notes: create, list, edit, delete and text search; tags with tag search and sorting; saving and restoring notes; note commands and tests (NT-01–NT-03). | [#13](https://github.com/Tetiana-cyber/Perry-the-Platypus/pull/13) |
