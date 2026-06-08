import logging
from dataclasses import dataclass, field
from typing import Any

from src.shared.domain.core.entities.chunk import ChildChunkEntity
from src.shared.domain.core.entities.document import DocumentStatus
from src.ingestion.chunking.chunkers.recursive_child_splitter import RecursiveChildSplitter

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CreateChildChunksInput:
    document_id: int

    def validate(self) -> None:
        if self.document_id <= 0:
            raise ValueError("document_id must be positive")


@dataclass(frozen=True)
class CreateChildChunksOutput:
    document_id: int
    child_chunks_created: int
    status: DocumentStatus


class CreateChildChunksUseCase:
    """
    Этап пайплайна после parent chunking:
    - берёт документ со статусом TEXT_PROCESSED
    - для каждого parent chunk создаёт child chunks
    - переводит документ в CHUNKED
    """

    def __init__(
        self,
        document_repository: Any,
        parent_chunk_repository: Any,
        child_chunk_repository: Any,
        child_splitter: RecursiveChildSplitter,
    ):
        self.document_repository = document_repository
        self.parent_chunk_repository = parent_chunk_repository
        self.child_chunk_repository = child_chunk_repository
        self.child_splitter = child_splitter

    async def execute(self, input_data: CreateChildChunksInput) -> CreateChildChunksOutput:
        input_data.validate()

        document = await self._fetch_document(input_data.document_id)
        self._validate_document_status(document)

        parent_chunks = await self._fetch_parent_chunks(document.id)
        await self._ensure_no_existing_children(document.id)

        entities = self._split_all_parents(parent_chunks, document.id)
        await self._save_and_update_status(document, entities)

        logger.info(
            "Document %s: %d parent chunks -> %d child chunks",
            document.id, len(parent_chunks), len(entities),
        )
        return CreateChildChunksOutput(
            document_id=document.id,
            child_chunks_created=len(entities),
            status=DocumentStatus.CHUNKED,
        )

    async def _fetch_document(self, document_id: int) -> Any:
        document = await self.document_repository.get(document_id)
        if not document:
            raise ValueError(f"Document with id={document_id} not found")
        return document

    def _validate_document_status(self, document: Any) -> None:
        if document.status != DocumentStatus.TEXT_PROCESSED.value:
            raise ValueError(
                f"Document status must be '{DocumentStatus.TEXT_PROCESSED.value}', "
                f"got '{document.status}'"
            )

    async def _fetch_parent_chunks(self, document_id: int) -> list:
        chunks = await self.parent_chunk_repository.get_by_document_id(document_id)
        if not chunks:
            raise ValueError(f"No parent chunks found for document id={document_id}")
        return chunks

    async def _ensure_no_existing_children(self, document_id: int) -> None:
        existing = await self.child_chunk_repository.get_by_document_id(document_id)
        if existing:
            raise ValueError(f"Child chunks already exist for document id={document_id}")

    def _split_all_parents(self, parent_chunks: list, doc_id: int) -> list[ChildChunkEntity]:
        """Разбивает все parent chunks на child chunks."""
        all_entities: list[ChildChunkEntity] = []

        for parent in parent_chunks:
            raw_children = self.child_splitter.split_parent(parent.text)
            for child in raw_children:
                all_entities.append(ChildChunkEntity(
                    parent_chunk_id=parent.id,
                    doc_id=doc_id,
                    text=child.text,
                    position_in_parent=child.position,
                ))

        if not all_entities:
            raise ValueError("No child chunks were generated")

        return all_entities

    async def _save_and_update_status(
        self, document: Any, entities: list[ChildChunkEntity],
    ) -> None:
        await self.child_chunk_repository.add_chunks(entities)
        document.status = DocumentStatus.CHUNKED.value
        await self.document_repository.session.flush()


# ---------------------------------------------------------------------------
# Batch use case
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DocumentChildChunkingResult:
    document_id: int
    success: bool
    child_chunks_created: int = 0
    error: str = ""


@dataclass(frozen=True)
class BatchCreateChildChunksOutput:
    total_found: int
    successful: int
    failed: int
    results: list[DocumentChildChunkingResult] = field(default_factory=list)


class BatchCreateChildChunksUseCase:
    """Находит все документы со статусом TEXT_PROCESSED и создаёт child chunks."""

    def __init__(
        self,
        document_repository: Any,
        create_child_chunks: CreateChildChunksUseCase,
    ):
        self.document_repository = document_repository
        self.create_child_chunks = create_child_chunks

    async def execute(self) -> BatchCreateChildChunksOutput:
        documents = await self.document_repository.get_by_status(
            DocumentStatus.TEXT_PROCESSED.value
        )

        results: list[DocumentChildChunkingResult] = []
        successful = 0
        failed = 0

        for doc in documents:
            try:
                output = await self.create_child_chunks.execute(
                    CreateChildChunksInput(document_id=doc.id)
                )
                results.append(DocumentChildChunkingResult(
                    document_id=doc.id,
                    success=True,
                    child_chunks_created=output.child_chunks_created,
                ))
                successful += 1
            except Exception as e:
                logger.error("Failed to create child chunks for document %s: %s", doc.id, e)
                results.append(DocumentChildChunkingResult(
                    document_id=doc.id,
                    success=False,
                    error=str(e),
                ))
                failed += 1

        logger.info(
            "Batch child chunking complete: %d found, %d ok, %d failed",
            len(documents), successful, failed,
        )
        return BatchCreateChildChunksOutput(
            total_found=len(documents),
            successful=successful,
            failed=failed,
            results=results,
        )
