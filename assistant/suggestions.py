"""Suggest the closest known command for a mistyped one."""

from collections.abc import Iterable
from difflib import get_close_matches

CUTOFF = 0.6


def suggest_command(text: str, commands: Iterable[str]) -> str | None:
    """Return the most similar command name, or None.

    Only returns a name: the caller decides what to show,
    nothing is executed here.
    """
    query = text.strip().casefold()
    if not query:
        return None
    # Compare normalized names, but return the name as registered.
    names = {name.strip().casefold(): name for name in commands}
    matches = get_close_matches(query, names, n=1, cutoff=CUTOFF)
    return names[matches[0]] if matches else None
