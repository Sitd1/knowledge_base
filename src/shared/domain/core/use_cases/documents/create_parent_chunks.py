import logging
from dataclasses import dataclass, field
from typing import Any

from src.shared.domain.core.entities.chunk import ParentChunkEntity, SectionLevel
from src.shared.domain.core.entities.document import DocumentStatus
from src.ingestion.chunking.chunkers import DocumentChunkerInterface

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CreateParentChunksInput:
    document_id: int

    def validate(self) -> None:
        if self.document_id <= 0:
            raise ValueError("document_id must be positive")


@dataclass(frozen=True)
class CreateParentChunksOutput:
    document_id: int
    parent_chunks_created: int
    status: DocumentStatus


class CreateParentChunksUseCase:
    """
    Этап 2 пайплайна:
    - берет markdown документа со статусом EXTRACTED
    - создает parent chunks
    - переводит документ в TEXT_PROCESSED
    """

    def __init__(
        self,
        document_repository: Any,
        parent_chunk_repository: Any,
        document_chunker: DocumentChunkerInterface
    ):
        self.document_repository = document_repository
        self.parent_chunk_repository = parent_chunk_repository
        self.document_chunker = document_chunker

    async def execute(self, input_data: CreateParentChunksInput) -> CreateParentChunksOutput:
        """Разбивает markdown документа на parent chunks.

        Parameters
        ----------
        input_data : CreateParentChunksInput
            Идентификатор документа для обработки.

        Returns
        -------
        CreateParentChunksOutput
            Результат с количеством созданных чанков и новым статусом.

        Raises
        ------
        ValueError
            Если документ не найден, имеет неверный статус или чанки уже существуют.
        """
        input_data.validate()

        document = await self._fetch_document(input_data.document_id)
        self._validate_document_status(document)
        text = self._extract_text(document)
        await self._ensure_no_existing_chunks(document.id)

        raw_chunks = self._split_text(text)
        entities = self._build_chunk_entities(document.id, raw_chunks)
        await self._save_and_update_status(document, entities)

        logger.info("Document %s chunked into %d parent chunks", document.id, len(entities))
        return self._build_output(document.id, len(entities))

    async def _fetch_document(self, document_id: int) -> Any:
        """Загружает документ по ID или бросает ValueError."""
        document = await self.document_repository.get(document_id)
        if not document:
            raise ValueError(f"Document with id={document_id} not found")
        return document

    def _validate_document_status(self, document: Any) -> None:
        """Проверяет, что документ в статусе EXTRACTED."""
        if document.status != DocumentStatus.EXTRACTED.value:
            raise ValueError(
                f"Document status must be '{DocumentStatus.EXTRACTED.value}', got '{document.status}'"
            )

    def _extract_text(self, document: Any) -> str:
        """Извлекает непустой markdown-текст из документа."""
        text = (document.content_markdown or "").strip()
        if not text:
            raise ValueError("Document content_markdown is empty")
        return text

    async def _ensure_no_existing_chunks(self, document_id: int) -> None:
        """Гарантирует, что parent chunks для документа ещё не созданы."""
        existing = await self.parent_chunk_repository.get_by_document_id(document_id)
        if existing:
            raise ValueError(f"Parent chunks already exist for document id={document_id}")

    def _split_text(self, text: str) -> list:
        """Разбивает текст на сырые чанки через document_chunker."""
        chunks = self.document_chunker.split_text(text)
        if not chunks:
            raise ValueError("No parent chunks were generated")
        return chunks

    def _build_chunk_entities(self, doc_id: int, raw_chunks: list) -> list[ParentChunkEntity]:
        """Преобразует сырые чанки в список ParentChunkEntity."""
        entities: list[ParentChunkEntity] = []
        for c in raw_chunks:
            deepest_key = max(c.headers, key=lambda k: int(k[1:])) if c.headers else None
            entities.append(ParentChunkEntity(
                doc_id=doc_id,
                text=c.text,
                position_in_doc=c.position,
                start_char=c.start_char,
                end_char=c.end_char,
                section_level=SectionLevel(deepest_key) if deepest_key else SectionLevel.NONE,
                section_title=c.headers.get(deepest_key) if deepest_key else None,
                headers=c.headers if c.headers else None,
            ))
        return entities

    async def _save_and_update_status(self, document: Any, entities: list[ParentChunkEntity]) -> None:
        """Сохраняет чанки и переводит документ в TEXT_PROCESSED."""
        await self.parent_chunk_repository.add_chunks(entities)
        document.status = DocumentStatus.TEXT_PROCESSED.value
        await self.document_repository.session.flush()

    def _build_output(self, document_id: int, chunks_count: int) -> CreateParentChunksOutput:
        """Формирует результат выполнения use case."""
        return CreateParentChunksOutput(
            document_id=document_id,
            parent_chunks_created=chunks_count,
            status=DocumentStatus.TEXT_PROCESSED,
        )


# ---------------------------------------------------------------------------
# Batch use case
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DocumentChunkingResult:
    document_id: int
    success: bool
    parent_chunks_created: int = 0
    error: str = ""


@dataclass(frozen=True)
class BatchCreateParentChunksOutput:
    total_found: int
    successful: int
    failed: int
    results: list[DocumentChunkingResult] = field(default_factory=list)


class BatchCreateParentChunksUseCase:
    """Находит все документы со статусом EXTRACTED и создаёт для них parent chunks."""

    def __init__(
        self,
        document_repository: Any,
        create_parent_chunks: CreateParentChunksUseCase,
    ):
        self.document_repository = document_repository
        self.create_parent_chunks = create_parent_chunks

    async def execute(self) -> BatchCreateParentChunksOutput:
        """Обрабатывает все EXTRACTED-документы последовательно.

        Returns
        -------
        BatchCreateParentChunksOutput
            Сводка: сколько найдено, сколько успешно, сколько с ошибками.
        """
        documents = await self.document_repository.get_by_status(
            DocumentStatus.EXTRACTED.value
        )

        results: list[DocumentChunkingResult] = []
        successful = 0
        failed = 0

        for doc in documents:
            try:
                output = await self.create_parent_chunks.execute(
                    CreateParentChunksInput(document_id=doc.id)
                )
                results.append(DocumentChunkingResult(
                    document_id=doc.id,
                    success=True,
                    parent_chunks_created=output.parent_chunks_created,
                ))
                successful += 1
            except Exception as e:
                logger.error("Failed to chunk document %s: %s", doc.id, e)
                results.append(DocumentChunkingResult(
                    document_id=doc.id,
                    success=False,
                    error=str(e),
                ))
                failed += 1

        logger.info(
            "Batch chunking complete: %d found, %d ok, %d failed",
            len(documents), successful, failed,
        )
        return BatchCreateParentChunksOutput(
            total_found=len(documents),
            successful=successful,
            failed=failed,
            results=results,
        )

