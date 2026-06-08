from src.ingestion.chunking.chunkers.base import ParentTextChunk
from src.shared.config.document_processor_config import DocumentProcessorConfig


class SimpleChunker:
    """Нарезает текст на крупные (parent) чанки скользящим окном с перекрытием."""

    def __init__(self, config: DocumentProcessorConfig) -> None:
        self._chunk_size = max(1, config.chunk_size)
        self._overlap = min(
            max(0, config.chunk_overlap),
            self._chunk_size - 1,
        )

    def split_text(self, text: str) -> list[ParentTextChunk]:
        if not text:
            return []

        ranges = self._compute_ranges(len(text))
        chunks: list[ParentTextChunk] = []

        for position, (start, end) in enumerate(ranges):
            chunk_text = text[start:end].strip()
            if not chunk_text:
                continue
            chunks.append(ParentTextChunk(
                text=chunk_text,
                position=position,
                start_char=start,
                end_char=end,
            ))

        return chunks

    def _compute_ranges(self, total: int) -> list[tuple[int, int]]:
        ranges: list[tuple[int, int]] = []
        start = 0
        while start < total:
            end = min(start + self._chunk_size, total)
            ranges.append((start, end))
            if end >= total:
                break
            start = end - self._overlap
        return ranges
