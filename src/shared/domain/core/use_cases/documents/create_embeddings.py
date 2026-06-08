# Single use case -- для одного документа:
# Принимает document_id
# Валидирует статус >= CHUNKED
# Собирает тексты для трех типов эмбеддингов
# Вызывает EmbeddingService.get_embeddings() батчами
# Сохраняет ChunkEmbedding записи через репозиторий
# Обновляет Document.status = COMPLETED
#
# Batch use case -- для всех подходящих документов.
# 1. Находим document_id
# 2. Убеждаемся, что нет Embedding для этого документа (или даже если есть тупо перезаписываем?)
# 3. Записываем Embedding
# 3.1 Записываем для
# Embedding  [batch]
#         ├─ embed(index_text)          → ChunkEmbedding[child_text]       (pgvector)
#         ├─ embed(parent.summary)      → ChunkEmbedding[parent_summary]   (pgvector)
#         └─ embed(document.summary)    → ChunkEmbedding[document_summary] (pgvector)

import logging
from dataclasses import dataclass, replace
from typing import Any
from src.shared.domain.core.entities.document import DocumentStatus
from src.shared.domain.core.entities.embedding import EmbeddingTypes, EmbeddingEntity

logger = logging.getLogger(__name__)


ALLOWED_STATUSES = {
    DocumentStatus.CHUNKED.value,
    DocumentStatus.COMPLETED.value,  # ToDo: Пересмотреть все статусы
}

# ---------------------------------------------------------------------------
# Single use case
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CreateEmbeddingsInput:
    document_id: int
    def validate(self) -> None:
        if self.document_id <= 0:
            raise ValueError("document_id must be positive")


@dataclass(frozen=True)
class CreateEmbeddingsOutput:
    document_id: int
    embedded: int
    skipped: int




@dataclass(frozen=True)
class TextForEmbedding:
    embedding_type: EmbeddingTypes
    text: str
    embedding: list[float] | None = None
    # id
    doc_id: int | None = None
    parent_chunk_id: int | None = None
    child_chunk_id: int | None = None

    def with_embedding(self, embedding: list[float]) -> "TextForEmbedding":
        return replace(self, embedding=embedding)


class CreateEmbeddingsUseCase:
    def __init__(
        self,
        document_repository: Any,
        parent_chunk_repository: Any,
        child_chunk_repository: Any,
        embedding_repository: Any,
        embedding_service: Any,
        batch_size: int = 100,
    ):
        self.document_repository = document_repository
        self.parent_chunk_repository = parent_chunk_repository
        self.child_chunk_repository = child_chunk_repository
        self.chunk_embedding_repository = embedding_repository
        self.embedding_service = embedding_service
        self.batch_size = batch_size

    async def execute(self, input_data: CreateEmbeddingsInput) -> CreateEmbeddingsOutput:
        input_data.validate()

        to_emb: list[TextForEmbedding] = []
        to_emb.extend(await self._get_document_summary(input_data.document_id))
        to_emb.extend(await self._get_parent_chunk_summary(input_data.document_id))
        to_emb.extend(await self._get_child_chunk_index_text(input_data.document_id))

        embedded = await self._batch_create_embeddings(to_emb)

        await self.document_repository.update_status(
            input_data.document_id, DocumentStatus.COMPLETED
        )

        logger.info(
            "document_id=%s embedded=%d",
            input_data.document_id,
            len(embedded),
        )

        return CreateEmbeddingsOutput(
            document_id=input_data.document_id,
            embedded=len(embedded),
            skipped=0,
        )

    # ------------------------------------------------------------------
    # Helpers: collect texts
    # ------------------------------------------------------------------

    async def _get_document_summary(self, document_id: int) -> list[TextForEmbedding]:
        document = await self._fetch_document(document_id)
        return [
            TextForEmbedding(
                embedding_type=EmbeddingTypes.DOCUMENT_SUMMARY,
                doc_id=document.id,
                text=document.summary,
            )
        ]

    async def _get_parent_chunk_summary(self, document_id: int) -> list[TextForEmbedding]:
        parent_chunks = await self._fetch_parent_chunks(document_id)
        return [
            TextForEmbedding(
                embedding_type=EmbeddingTypes.PARENT_SUMMARY,
                doc_id=chunk.doc_id,
                parent_chunk_id=chunk.id,
                text=chunk.summary,
            )
            for chunk in parent_chunks
        ]

    async def _get_child_chunk_index_text(self, document_id: int) -> list[TextForEmbedding]:
        child_chunks = await self._fetch_child_chunks(document_id)
        return [
            TextForEmbedding(
                embedding_type=EmbeddingTypes.CHILD_TEXT,
                doc_id=chunk.doc_id,
                parent_chunk_id=chunk.parent_chunk_id,
                child_chunk_id=chunk.id,
                text=chunk.index_text,
            )
            for chunk in child_chunks
        ]

    # ------------------------------------------------------------------
    # Helpers: fetch & validate
    # ------------------------------------------------------------------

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

    async def _fetch_document(self, document_id: int) -> Any:
        document = await self.document_repository.get(document_id)
        if not document:
            raise ValueError(f"Document with id={document_id} not found")
        self._validate_status(document)
        self._validate_summary(document)
        return document

    async def _fetch_parent_chunks(self, document_id: int) -> Any:
        parent_chunks = await self.parent_chunk_repository.get_by_document_id(document_id)
        if not parent_chunks:
            raise ValueError(f"Parent chunks for document id={document_id} not found")
        return parent_chunks

    async def _fetch_child_chunks(self, document_id: int) -> list:
        child_chunks = await self.child_chunk_repository.get_by_document_id(document_id)
        if not child_chunks:
            raise ValueError(f"No child chunks found for document id={document_id}")
        return child_chunks

    # ------------------------------------------------------------------
    # Helpers: embedding
    # ------------------------------------------------------------------

    def _to_embedding_entity(self, item: TextForEmbedding) -> EmbeddingEntity:
        entity = EmbeddingEntity(
            doc_id=item.doc_id,
            parent_chunk_id=item.parent_chunk_id,
            child_chunk_id=item.child_chunk_id,
            embedding=item.embedding,
            model_name=self.embedding_service.model,
            embedding_type=item.embedding_type,
        )
        return entity


    async def _create_embeddings(self, texts: list[TextForEmbedding]) -> list[EmbeddingEntity]:
        raw = [t.text for t in texts]
        embeddings = await self.embedding_service.aembed_documents(raw)
        entities = [
            self._to_embedding_entity(t.with_embedding(emb))
            for t, emb in zip(texts, embeddings)
        ]
        return entities

    async def _batch_create_embeddings(self, texts: list[TextForEmbedding]) -> list[EmbeddingEntity]:
        result: list[EmbeddingEntity] = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i: i + self.batch_size]
            embedded_batch = await self._create_embeddings(batch)
            await self.chunk_embedding_repository.bulk_upsert(embedded_batch)
            result.extend(embedded_batch)
        return result


# ----------------------------------------------------------------
# Batch
# ----------------------------------------------------------------

@dataclass(frozen=True)
class BatchCreateEmbeddingsOutput:
    total: int
    succeeded: int
    failed: int

class BatchCreateEmbeddingsUseCase:
    def __init__(
        self,
        document_repository: Any,
        create_embeddings_use_case: CreateEmbeddingsUseCase,
    ):
        self.document_repository = document_repository
        self.create_embeddings_use_case = create_embeddings_use_case

    async def execute(self) -> BatchCreateEmbeddingsOutput:
        documents = await self.document_repository.get_documents_without_embeddings()

        if not documents:
            logger.info("No documents without embeddings found")
            return BatchCreateEmbeddingsOutput(total=0, succeeded=0, failed=0)

        logger.info("Found %d documents without embeddings", len(documents))

        succeeded, failed = 0, 0
        for document in documents:
            try:
                await self.create_embeddings_use_case.execute(
                    CreateEmbeddingsInput(document_id=document.id)
                )
                succeeded += 1
                logger.info("Embedded document_id=%d", document.id)
            except Exception as e:
                failed += 1
                logger.error("Failed to embed document_id=%d: %s", document.id, e)

        return BatchCreateEmbeddingsOutput(
            total=len(documents),
            succeeded=succeeded,
            failed=failed,
        )
