import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

from src.shared.domain.core.entities.document import DocumentStatus
from src.shared.config.llm_config import llm_config  # ToDo: убрать
from src.ingestion.summarization.chunk_contextualizer import ChunkContextualizer

logger = logging.getLogger(__name__)


ALLOWED_STATUSES = {
    DocumentStatus.CHUNKED.value,
    DocumentStatus.COMPLETED.value,
}


def _build_breadcrumb(headers: dict | None) -> str | None:
    """Собирает breadcrumb из иерархии заголовков ParentChunk.headers."""
    if not headers:
        return None
    parts = [v for _, v in sorted(headers.items()) if v]
    return " > ".join(parts) if parts else None


# ---------------------------------------------------------------------------
# Single use case
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ContextualizeChildChunksInput:
    document_id: int

    def validate(self) -> None:
        if self.document_id <= 0:
            raise ValueError("document_id must be positive")


@dataclass(frozen=True)
class ContextualizeChildChunksOutput:
    document_id: int
    chunks_contextualized: int
    chunks_skipped: int


class ContextualizeChildChunksUseCase:
    """
    Шаг 5 пайплайна:
    - берёт child chunks документа (статус >= CHUNKED)
    - для каждого генерирует context через LLM (document_summary + parent info + child text)
    - сохраняет в ChildChunk.context
    Не меняет статус документа — это обогащение.
    """

    def __init__(
        self,
        document_repository: Any,
        parent_chunk_repository: Any,
        child_chunk_repository: Any,
        chunk_contextualizer: ChunkContextualizer,
    ):
        self.document_repository = document_repository
        self.parent_chunk_repository = parent_chunk_repository
        self.child_chunk_repository = child_chunk_repository
        self.chunk_contextualizer = chunk_contextualizer

    async def execute(
        self, input_data: ContextualizeChildChunksInput,
    ) -> ContextualizeChildChunksOutput:
        input_data.validate()

        document = await self._fetch_document(input_data.document_id)
        self._validate_status(document)
        self._validate_summary(document)

        parent_chunks = await self._fetch_parent_chunks(document.id)
        contextualized, skipped = await self._contextualize_all(
            document_summary=document.summary,
            parent_chunks=parent_chunks,
        )

        await self.child_chunk_repository.session.flush()

        logger.info(
            "Document %d: %d child chunks contextualized, %d skipped",
            document.id, contextualized, skipped,
        )
        return ContextualizeChildChunksOutput(
            document_id=document.id,
            chunks_contextualized=contextualized,
            chunks_skipped=skipped,
        )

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

    def _validate_summary(self, document: Any) -> None:
        if not document.summary:
            raise ValueError(
                f"Document id={document.id} has no summary. "
                "Run document summarization (Step 3) first."
            )

    async def _fetch_parent_chunks(self, document_id: int) -> list:
        chunks = await self.parent_chunk_repository.get_by_document_id(document_id)
        if not chunks:
            raise ValueError(f"No parent chunks found for document id={document_id}")
        return chunks

    async def _contextualize_all(
        self,
        document_summary: str,
        parent_chunks: list,
    ) -> tuple[int, int]:
        contextualized = 0
        skipped = 0

        for parent in parent_chunks:
            children = await self.child_chunk_repository.get_by_parent_chunk_id(parent.id)
            breadcrumb = _build_breadcrumb(getattr(parent, "headers", None))

            for child in children:
                if child.context:
                    skipped += 1
                    continue

                context = await self.chunk_contextualizer.contextualize(
                    document_summary=document_summary,
                    parent_section_title=parent.section_title,
                    parent_text=parent.text,
                    child_text=child.text,
                    header_breadcrumb=breadcrumb,
                )
                child.context = context
                contextualized += 1

        return contextualized, skipped


# ---------------------------------------------------------------------------
# Batch use case
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ChildChunkContextResult:
    document_id: int
    success: bool
    chunks_contextualized: int = 0
    chunks_skipped: int = 0
    error: str = ""


@dataclass(frozen=True)
class BatchContextualizeChildChunksOutput:
    total_found: int
    successful: int
    failed: int
    results: list[ChildChunkContextResult] = field(default_factory=list)


class BatchContextualizeChildChunksUseCase:
    """Находит все подходящие документы и генерирует context для их child chunks."""

    def __init__(
        self,
        document_repository: Any,
        contextualize_child_chunks: ContextualizeChildChunksUseCase,
    ):
        self.document_repository = document_repository
        self.contextualize_child_chunks = contextualize_child_chunks

    async def execute(self) -> BatchContextualizeChildChunksOutput:
        documents = await self._find_eligible_documents()

        results: list[ChildChunkContextResult] = []
        successful = 0
        failed = 0

        for i, doc in enumerate(documents):
            if i > 0:
                await asyncio.sleep(llm_config.batch_delay_seconds)

            try:
                output = await self.contextualize_child_chunks.execute(
                    ContextualizeChildChunksInput(document_id=doc.id)
                )
                results.append(ChildChunkContextResult(
                    document_id=doc.id,
                    success=True,
                    chunks_contextualized=output.chunks_contextualized,
                    chunks_skipped=output.chunks_skipped,
                ))
                successful += 1
            except Exception as e:
                logger.error(
                    "Failed to contextualize child chunks for document %s: %s",
                    doc.id, e,
                )
                results.append(ChildChunkContextResult(
                    document_id=doc.id,
                    success=False,
                    error=str(e),
                ))
                failed += 1

        logger.info(
            "Batch child chunk contextualization: %d found, %d ok, %d failed",
            len(documents), successful, failed,
        )
        return BatchContextualizeChildChunksOutput(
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
