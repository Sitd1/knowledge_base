import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

from src.shared.domain.core.entities.document import DocumentStatus
from src.shared.config.llm_config import llm_config  # ToDo: убрать
from src.ingestion.summarization.summarizer import DocumentSummarizer

logger = logging.getLogger(__name__)


ALLOWED_STATUSES_FOR_SUMMARY = {
    DocumentStatus.EXTRACTED.value,
    DocumentStatus.TEXT_PROCESSED.value,
    DocumentStatus.CHUNKED.value,
    DocumentStatus.COMPLETED.value,
}


# ---------------------------------------------------------------------------
# Single use case
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SummarizeDocumentInput:
    document_id: int

    def validate(self) -> None:
        if self.document_id <= 0:
            raise ValueError("document_id must be positive")


@dataclass(frozen=True)
class SummarizeDocumentOutput:
    document_id: int
    summary: str


class SummarizeDocumentUseCase:
    """
    Шаг 3 пайплайна:
    - берёт content_markdown документа (статус >= EXTRACTED)
    - генерирует summary через LLM
    - сохраняет в Document.summary
    Не меняет статус документа — это обогащение, а не переход по конвейеру.
    """

    def __init__(
        self,
        document_repository: Any,
        document_summarizer: DocumentSummarizer,
    ):
        self.document_repository = document_repository
        self.document_summarizer = document_summarizer

    async def execute(self, input_data: SummarizeDocumentInput) -> SummarizeDocumentOutput:
        input_data.validate()

        document = await self._fetch_document(input_data.document_id)
        self._validate_status(document)
        self._validate_no_summary(document)
        text = self._extract_text(document)

        summary = await self.document_summarizer.summarize(text)

        document.summary = summary
        await self.document_repository.session.flush() # ToDo исправить, чтобы flush (и подобные были в репозитории)

        logger.info("Document %s summarized (%d chars)", document.id, len(summary))
        return SummarizeDocumentOutput(
            document_id=document.id,
            summary=summary,
        )

    async def _fetch_document(self, document_id: int) -> Any:
        document = await self.document_repository.get(document_id)
        if not document:
            raise ValueError(f"Document with id={document_id} not found")
        return document

    def _validate_status(self, document: Any) -> None:
        if document.status not in ALLOWED_STATUSES_FOR_SUMMARY:
            raise ValueError(
                f"Document status must be one of {ALLOWED_STATUSES_FOR_SUMMARY}, "
                f"got '{document.status}'"
            )

    def _validate_no_summary(self, document: Any) -> None:
        if document.summary:
            raise ValueError(
                f"Document id={document.id} already has a summary"
            )

    def _extract_text(self, document: Any) -> str:
        text = (document.content_markdown or "").strip()
        if not text:
            raise ValueError("Document content_markdown is empty")
        return text


# ---------------------------------------------------------------------------
# Batch use case
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DocumentSummaryResult:
    document_id: int
    success: bool
    summary: str = ""
    error: str = ""


@dataclass(frozen=True)
class BatchSummarizeDocumentsOutput:
    total_found: int
    successful: int
    failed: int
    results: list[DocumentSummaryResult] = field(default_factory=list)


class BatchSummarizeDocumentsUseCase:
    """Находит все документы без summary (статус >= EXTRACTED) и генерирует summary."""

    def __init__(
        self,
        document_repository: Any,
        summarize_document: SummarizeDocumentUseCase,
    ):
        self.document_repository = document_repository
        self.summarize_document = summarize_document

    async def execute(self) -> BatchSummarizeDocumentsOutput:
        documents = await self._find_documents_without_summary()

        results: list[DocumentSummaryResult] = []
        successful = 0
        failed = 0

        for i, doc in enumerate(documents):
            if i > 0:
                await asyncio.sleep(llm_config.batch_delay_seconds)

            try:
                output = await self.summarize_document.execute(
                    SummarizeDocumentInput(document_id=doc.id)
                )
                results.append(DocumentSummaryResult(
                    document_id=doc.id,
                    success=True,
                    summary=output.summary,
                ))
                successful += 1
            except Exception as e:
                logger.error("Failed to summarize document %s: %s", doc.id, e)
                results.append(DocumentSummaryResult(
                    document_id=doc.id,
                    success=False,
                    error=str(e),
                ))
                failed += 1

        logger.info(
            "Batch summarization complete: %d found, %d ok, %d failed",
            len(documents), successful, failed,
        )
        return BatchSummarizeDocumentsOutput(
            total_found=len(documents),
            successful=successful,
            failed=failed,
            results=results,
        )

    async def _find_documents_without_summary(self) -> list:
        all_docs = []
        for status in ALLOWED_STATUSES_FOR_SUMMARY:
            docs = await self.document_repository.get_by_status(status)
            all_docs.extend(docs)
        return [doc for doc in all_docs if not doc.summary]
