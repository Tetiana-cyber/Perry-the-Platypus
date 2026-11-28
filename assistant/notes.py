"""Note model and notebook interfaces."""

from __future__ import annotations

from uuid import uuid4


class Note:
    """Hold a note's identifier, text, and independent tag list."""

    def __init__(self, text: str) -> None:
        self.id = str(uuid4())
        self.text = text
        self.tags: list[str] = []

    def to_dict(self) -> dict:
        raise NotImplementedError("Note serialization is not available yet.")

    @classmethod
    def from_dict(cls, data: dict) -> Note:
        raise NotImplementedError("Note restoration is not available yet.")


class NoteBook:
    """Hold the note collection for the application."""

    def __init__(self) -> None:
        self._notes: dict[str, Note] = {}

    def add_note(self, text: str) -> Note:
        raise NotImplementedError("Adding notes is not available yet.")

    def get_note(self, note_id: str) -> Note:
        raise NotImplementedError("Note lookup is not available yet.")

    def list_notes(self) -> list[Note]:
        return list(self._notes.values())

    def update_note(self, note_id: str, text: str) -> Note:
        raise NotImplementedError("Editing notes is not available yet.")

    def delete_note(self, note_id: str) -> None:
        raise NotImplementedError("Deleting notes is not available yet.")

    def search_notes(self, query: str) -> list[Note]:
        raise NotImplementedError("Searching notes is not available yet.")

    def add_tags(self, note_id: str, tags: list[str]) -> Note:
        raise NotImplementedError("Adding tags is not available yet.")

    def find_by_tag(self, tag: str) -> list[Note]:
        raise NotImplementedError("Tag lookup is not available yet.")

    def sort_by_tags(self, tags: list[str]) -> list[Note]:
        raise NotImplementedError("Sorting by tags is not available yet.")

    def to_dict(self) -> list[dict]:
        return [note.to_dict() for note in self.list_notes()]

    @classmethod
    def from_dict(cls, data: list[dict]) -> NoteBook:
        if data != []:
            raise NotImplementedError("Loading notes is not available yet.")
        return cls()
