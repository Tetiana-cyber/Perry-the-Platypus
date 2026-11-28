"""Storage interfaces for the assistant's two collections."""

from pathlib import Path


class SaveError(OSError):
    """Report that the current in-memory changes could not be saved."""


def load_data(path: Path) -> dict:
    """Start with empty books only when there is no data file."""
    try:
        path.lstat()
    except FileNotFoundError:
        return {"schema_version": 1, "contacts": [], "notes": []}
    raise ValueError("An existing data file cannot be loaded by this version.")


def save_data(data: dict, path: Path) -> None:
    """Report unavailable persistence without touching the path."""
    raise SaveError("Writing data is not available yet.")
