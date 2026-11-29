"""Note model and notebook interfaces."""

from __future__ import annotations

from uuid import uuid4


class Note:
    """Hold a note's identifier, text, and independent tag list."""

    def __init__(
        self,
        text: str,
        *,
        note_id: str | None = None,
        tags: list[str] | None = None,
    ) -> None:
        """Create a note; a new UUID is generated when no ID is given."""
        self.id = note_id if note_id is not None else str(uuid4())
        self.text = text
        self.tags: list[str] = list(tags) if tags is not None else []

    def to_dict(self) -> dict:
        """Return a JSON-ready record with ID, text and tags."""
        return {
            "id": self.id,
            "text": self.text,
            "tags": list(self.tags),
        }

    @classmethod
    def from_dict(cls, data: dict) -> Note:
        """Restore a note from a JSON record; raise ValueError if invalid."""
        if not isinstance(data, dict):
            raise ValueError("Note data must be a dictionary.")
        note_id = data.get("id")
        text = data.get("text")
        tags = data.get("tags", [])
        if not isinstance(note_id, str) or not note_id.strip():
            raise ValueError("Note id must be a non-empty string.")
        if not isinstance(text, str):
            raise ValueError("Note text must be a string.")
        if not isinstance(tags, list) or not all(
            isinstance(t, str) for t in tags
        ):
            raise ValueError("Note tags must be a list of strings.")
        return cls(text=text, note_id=note_id, tags=tags)


class NoteBook:
    """Hold the note collection for the application."""

    def __init__(self) -> None:
        """Create an empty notebook."""
        self._notes: dict[str, Note] = {}

    @staticmethod
    def _normalize_tag(tag: str) -> str:
        """Return the tag trimmed and in lower case."""
        return tag.strip().casefold()

    @classmethod
    def _normalize_tags(cls, tags: list[str] | str) -> list[str]:
        """Normalize a list or comma-separated string of tags.

        Duplicates are dropped and order is kept. Raises ValueError for
        an empty list or an empty tag.
        """
        raw_items = tags.split(",") if isinstance(tags, str) else list(tags)
        if not raw_items:
            raise ValueError("Tags list cannot be empty.")
        normalized: list[str] = []
        for item in raw_items:
            if not isinstance(item, str):
                raise ValueError("Each tag must be a string.")
            tag = cls._normalize_tag(item)
            if not tag:
                raise ValueError("Tag cannot be empty.")
            if tag not in normalized:
                normalized.append(tag)
        return normalized

    @staticmethod
    def _validate_text(text: str) -> str:
        """Return the text; raise ValueError if it is empty."""
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Note text cannot be empty.")
        return text

    def add_note(self, text: str) -> Note:
        """Add a note with trimmed text and return it."""
        clean_text = self._validate_text(text).strip()
        note = Note(text=clean_text)
        self._notes[note.id] = note
        return note

    def get_note(self, note_id: str) -> Note:
        """Return the note with this ID; raise ValueError if missing."""
        if note_id not in self._notes:
            raise ValueError(f"Note with ID '{note_id}' was not found.")
        return self._notes[note_id]

    def list_notes(self) -> list[Note]:
        """Return all notes in the order they were added."""
        return list(self._notes.values())

    def update_note(self, note_id: str, text: str) -> Note:
        """Replace the note text; ID and tags stay the same."""
        clean_text = self._validate_text(text).strip()
        note = self.get_note(note_id)
        note.text = clean_text
        return note

    def delete_note(self, note_id: str) -> None:
        """Delete the note; raise ValueError if it does not exist."""
        self.get_note(note_id)
        del self._notes[note_id]

    def search_notes(self, query: str) -> list[Note]:
        """Return notes whose text contains the query, ignoring case."""
        if not isinstance(query, str):
            raise ValueError("Search query cannot be empty.")
        normalized = query.strip().casefold()
        if not normalized:
            raise ValueError("Search query cannot be empty.")
        return [
            note
            for note in self._notes.values()
            if normalized in note.text.casefold()
        ]

    def add_tags(self, note_id: str, tags: list[str]) -> Note:
        """Add normalized tags to a note, skipping ones it already has."""
        normalized_tags = self._normalize_tags(tags)
        note = self.get_note(note_id)
        current_tags: list[str] = []
        for existing in note.tags:
            norm_existing = self._normalize_tag(existing)
            if norm_existing and norm_existing not in current_tags:
                current_tags.append(norm_existing)
        for tag in normalized_tags:
            if tag not in current_tags:
                current_tags.append(tag)
        note.tags = current_tags
        return note

    def find_by_tag(self, tag: str) -> list[Note]:
        """Return notes that have exactly this tag, ignoring case."""
        if not isinstance(tag, str):
            raise ValueError("Tag for search cannot be empty.")
        normalized = self._normalize_tag(tag)
        if not normalized:
            raise ValueError("Tag for search cannot be empty.")
        return [
            note
            for note in self._notes.values()
            if any(self._normalize_tag(t) == normalized for t in note.tags)
        ]

    def sort_by_tags(self, tags: list[str]) -> list[Note]:
        """Rank by matching tag count and keep book order for ties."""
        selected = set(self._normalize_tags(tags))

        def match_count(note: Note) -> int:
            """Count how many of the selected tags the note has."""
            note_tags = {self._normalize_tag(tag) for tag in note.tags}
            return len(selected & note_tags)

        return sorted(self._notes.values(), key=match_count, reverse=True)

    def to_dict(self) -> list[dict]:
        """Return all notes as JSON-ready records."""
        return [note.to_dict() for note in self.list_notes()]

    @classmethod
    def from_dict(cls, data: list[dict]) -> NoteBook:
        """Restore a notebook from records; duplicate IDs are an error."""
        if not isinstance(data, list):
            raise ValueError("Notes data must be a list.")
        book = cls()
        for item in data:
            note = Note.from_dict(item)
            if note.id in book._notes:
                raise ValueError(f"Duplicate note ID '{note.id}'.")
            cls._validate_text(note.text)
            if note.tags:
                note.tags = cls._normalize_tags(note.tags)
            book._notes[note.id] = note
        return book
