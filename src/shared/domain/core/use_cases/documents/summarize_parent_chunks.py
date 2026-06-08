import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

from src.shared.domain.core.entities.document import DocumentStatus
from src.shared.config.llm_config import llm_config # ToDo: убрать
from src.ingestion.summarization.chunk_summarizer import ChunkSummarizer

logger = logging.getLogger(__name__)


ALLOWED_STATUSES = {
    DocumentStatus.TEXT_PROCESSED.value,
    DocumentStatus.CHUNKED.value,
    DocumentStatus.COMPLETED.value,
}


# ---------------------------------------------------------------------------
# Single use case
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SummarizeParentChunksInput:
    document_id: int

    def validate(self) -> None:
        if self.document_id <= 0:
            raise ValueError("document_id must be positive")


@dataclass(frozen=True)
class SummarizeParentChunksOutput:
    document_id: int
    chunks_summarized: int
    chunks_skipped: int


class SummarizeParentChunksUseCase:
    """
    Шаг 4 пайплайна:
    - берёт parent chunks документа (статус >= TEXT_PROCESSED)
    - генерирует summary для каждого через LLM
    - сохраняет в ParentChunk.summary
    Не меняет статус документа — это обогащение.
    """

    def __init__(
        self,
        document_repository: Any,
        parent_chunk_repository: Any,
        chunk_summarizer: ChunkSummarizer,
    ):
        self.document_repository = document_repository
        self.parent_chunk_repository = parent_chunk_repository
        self.chunk_summarizer = chunk_summarizer

    async def execute(self, input_data: SummarizeParentChunksInput) -> SummarizeParentChunksOutput:
        input_data.validate()

        document = await self._fetch_document(input_data.document_id)
        self._validate_status(document)

        chunks = await self._fetch_chunks(document.id)
        summarized, skipped = await self._summarize_chunks(chunks)

        await self.parent_chunk_repository.session.flush()

        logger.info(
            "Document %d: %d parent chunks summarized, %d skipped",
            document.id, summarized, skipped,
        )
        return self._build_output(document.id, summarized, skipped)

    async def _fetch_document(self, document_id: int) -> Any:
        document = await self.document_repository.get(document_id)
        if not document:
            raise ValueError(f"Document with id={document_id} not found")
        return document

    def _validate_status(self, document: Any) -> None:
        if document.status not in ALLOWED_STATUSES:
            raise ValueError(
                f"Document status must be one of {ALLOWED_STATUSES}, "
                f"got '{document.status}'"
            )

    async def _fetch_chunks(self, document_id: int) -> list:
        """Загружает parent chunks документа или бросает ValueError."""
        chunks = await self.parent_chunk_repository.get_by_document_id(document_id)
        if not chunks:
            raise ValueError(f"No parent chunks found for document id={document_id}")
        return chunks

    async def _summarize_chunks(self, chunks: list) -> tuple[int, int]:
        """Суммаризирует чанки без summary, возвращает (summarized, skipped)."""
        summarized = 0
        skipped = 0

        for chunk in chunks:
            if chunk.summary:
                skipped += 1
                continue

            summary = await self.chunk_summarizer.summarize(
                chunk_text=chunk.text,
                section_title=chunk.section_title,
            )
            chunk.summary = summary
            summarized += 1

        return summarized, skipped

    def _build_output(
        self, document_id: int, summarized: int, skipped: int,
    ) -> SummarizeParentChunksOutput:
        """Формирует результат выполнения use case."""
        return SummarizeParentChunksOutput(
            document_id=document_id,
            chunks_summarized=summarized,
            chunks_skipped=skipped,
        )


# ---------------------------------------------------------------------------
# Batch use case
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ParentChunkSummaryResult:
    document_id: int
    success: bool
    chunks_summarized: int = 0
    chunks_skipped: int = 0
    error: str = ""


@dataclass(frozen=True)
class BatchSummarizeParentChunksOutput:
    total_found: int
    successful: int
    failed: int
    results: list[ParentChunkSummaryResult] = field(default_factory=list)


class BatchSummarizeParentChunksUseCase:
    """Находит все документы с parent chunks без summary и генерирует summary."""

    def __init__(
        self,
        document_repository: Any,
        summarize_parent_chunks: SummarizeParentChunksUseCase,
    ):
        self.document_repository = document_repository
        self.summarize_parent_chunks = summarize_parent_chunks

    async def execute(self) -> BatchSummarizeParentChunksOutput:
        documents = await self._find_eligible_documents()

        results: list[ParentChunkSummaryResult] = []
        successful = 0
        failed = 0

        for i, doc in enumerate(documents):
            if i > 0:
                await asyncio.sleep(llm_config.batch_delay_seconds)

            try:
                output = await self.summarize_parent_chunks.execute(
                    SummarizeParentChunksInput(document_id=doc.id)
                )
                results.append(ParentChunkSummaryResult(
                    document_id=doc.id,
                    success=True,
                    chunks_summarized=output.chunks_summarized,
                    chunks_skipped=output.chunks_skipped,
                ))
                successful += 1
            except Exception as e:
                logger.error("Failed to summarize parent chunks for document %s: %s", doc.id, e)
                results.append(ParentChunkSummaryResult(
                    document_id=doc.id,
                    success=False,
                    error=str(e),
                ))
                failed += 1

        logger.info(
            "Batch parent chunk summarization: %d found, %d ok, %d failed",
            len(documents), successful, failed,
        )
        return BatchSummarizeParentChunksOutput(
            total_found=len(documents),
            successful=successful,
            failed=failed,
            results=results,
        )

    async def _find_eligible_documents(self) -> list:
        all_docs = []
        for status in ALLOWED_STATUSES:
            docs = await self.document_repository.get_by_status(status)
            all_docs.extend(docs)
        return all_docs
