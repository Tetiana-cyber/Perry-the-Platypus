"""Interface for optional suggestions after an unknown command."""

from collections.abc import Iterable


def suggest_command(text: str, commands: Iterable[str]) -> str | None:
    """Return no suggestion until approximate matching is available."""
    return None
