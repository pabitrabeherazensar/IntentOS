from typing import Iterator, Protocol


class Source(Protocol):
    def messages(self) -> Iterator[dict]:
        """Yield raw messages: id, thread_id, author, text, link. Raw text never leaves ingest()."""
