"""Load and save the assistant's data as a JSON file.

The module only moves plain dictionaries between memory and disk.
It knows nothing about contacts or notes: the books convert themselves
with to_dict()/from_dict(), and main.py decides when to save.
"""

import json
import os
import tempfile
from pathlib import Path

SCHEMA_VERSION = 1


class SaveError(OSError):
    """Report that the current in-memory changes could not be saved."""


def _empty_data() -> dict:
    """Return the data of a first run: both books are empty."""
    return {"schema_version": SCHEMA_VERSION, "contacts": [], "notes": []}


def load_data(path: Path) -> dict:
    """Read the data file, or return empty books if it does not exist.

    Raise ValueError if the file exists but is not valid data for this
    version. The file is never changed here, so a damaged file is kept
    for the user instead of being overwritten with empty books.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return _empty_data()
    except UnicodeDecodeError as error:
        raise ValueError(f"Data file is not UTF-8 text: {path}") from error

    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(f"Data file is not valid JSON: {path}") from error

    if not isinstance(data, dict):
        raise ValueError("Data file must contain a JSON object.")
    version = data.get("schema_version")
    # True == 1 and 1.0 == 1 in Python, so check the exact type as well.
    if type(version) is not int or version != SCHEMA_VERSION:
        raise ValueError(f"Unsupported data schema version: {version!r}")
    for key in ("contacts", "notes"):
        if not isinstance(data.get(key), list):
            raise ValueError(f"Data file must contain a '{key}' list.")
    # Keys this version does not know would be dropped by the next save,
    # so refuse the file instead of losing them silently.
    unknown = sorted(set(data) - {"schema_version", "contacts", "notes"})
    if unknown:
        raise ValueError(f"Data file has unknown keys: {', '.join(unknown)}")
    return data


def save_data(data: dict, path: Path) -> None:
    """Write data atomically: the old file stays intact if writing fails.

    The JSON goes to a temporary file in the same folder first and then
    replaces the data file in one step. The folder is created on the
    first save.
    """
    # Serialize and encode before touching the disk: a TypeError for a
    # value JSON cannot store or a UnicodeEncodeError for text UTF-8
    # cannot encode then leaves no temporary file behind.
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    payload = text.encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)

    temp_file = tempfile.NamedTemporaryFile(
        "wb",
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    )
    temp_path = Path(temp_file.name)
    try:
        with temp_file:
            temp_file.write(payload)
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_path, path)
    except OSError:
        # Remove the half-written copy; the old data file is untouched.
        temp_path.unlink(missing_ok=True)
        raise
