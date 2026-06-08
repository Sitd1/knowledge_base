import logging
from dataclasses import dataclass
from typing import Optional, Any

from src.shared.domain.core.entities.document import UploadedDocument, DocumentStatus
from src.shared.domain.core.services.content_hash import sha256_bytes  # ToDo: убрать и передавать уже в инициализации

logger = logging.getLogger(__name__)


@dataclass
class UploadFileInput:
    """Входные данные для загрузки файла"""
    file_name: str
    file_content: bytes
    stream_name: str
    stage_name: Optional[str] = None
    project_name: Optional[str] = None
    meta_info: Optional[dict] = None

    def validate(self) -> None:
        """Валидация входных данных"""
        if not self.file_name:
            raise ValueError("File name cannot be empty")
        if not self.file_content:
            raise ValueError("File content cannot be empty")
        if not self.stream_name:
            raise ValueError("Stream name cannot be empty")

@dataclass(frozen=True)
class UploadFileOutput:
    document_id: int
    file_name: str
    content_hash: str
    extension: str
    file_size: int
    is_duplicate: bool
    status: DocumentStatus
    stream_name: str
    stage_name: Optional[str] = None
    project_name: Optional[str] = None


class UploadFileUseCase:
    """Use case для загрузки и обработки документа"""
    
    def __init__(
            self,
            stream_repository: Any,
            stage_repository: Any,
            project_repository: Any,
            document_repository: Any,
            document_processor: Any
    ):
        self.stream_repository = stream_repository
        self.stage_repository = stage_repository
        self.project_repository = project_repository
        self.document_repository = document_repository
        self.document_processor = document_processor

    async def execute(self, input_data: UploadFileInput) -> UploadFileOutput:
        """
        Выполняет загрузку и экстракцию документа:
        1. Извлекает данные из файла (ExtractedDocument)
        2. Проверяет дубликат
        3. Создает бизнес-entity (UploadedDocument)
        4. Сохраняет документ со статусом EXTRACTED
        """
        input_data.validate()
        logger.info("Processing file: %s", input_data.file_name)

        content_hash = self._build_content_hash(input_data.file_content)
        existing_doc = await self._get_existing_document(content_hash)
        duplicate_output = self._build_duplicate_output_if_any(existing_doc, input_data)
        if duplicate_output:
            logger.info("Duplicate found for %s, returning existing", input_data.file_name)
            return duplicate_output

        extracted = await self._extract_document(input_data)
        stream, stage_id, project_id = await self._resolve_hierarchy(input_data)
        entity = self._build_uploaded_entity(input_data, extracted, content_hash)
        entity = self._prepare_entity_for_repository(entity)
        doc = await self._save_document(entity, stream.id, stage_id, project_id)
        logger.debug("Document saved with ID: %d", doc.id)

        return self._build_created_output(doc, input_data)

    def _build_content_hash(self, file_content: bytes) -> str:
        """Вычисляет SHA-256 хэш содержимого файла."""
        return sha256_bytes(file_content)

    async def _get_existing_document(self, content_hash: str) -> Optional[Any]:
        """Ищет существующий документ по content_hash."""
        return await self.document_repository.get_by_content_hash(content_hash)

    def _build_duplicate_output_if_any(
        self, existing_doc: Optional[Any], input_data: UploadFileInput
    ) -> Optional[UploadFileOutput]:
        """Формирует output для дубликата или возвращает None."""
        if not existing_doc:
            return None

        existing_stream_name = (
            existing_doc.stream.stream_name if existing_doc.stream else None
        )
        existing_stage_name = (
            existing_doc.stage.stage_name if existing_doc.stage else None
        )
        existing_project_name = (
            existing_doc.project.project_name if existing_doc.project else None
        )

        if (
            existing_stream_name != input_data.stream_name
            or existing_stage_name != input_data.stage_name
            or existing_project_name != input_data.project_name
        ):
            raise ValueError(
                "Document with same content hash already exists in another stream/stage/project"
            )

        return UploadFileOutput(
            document_id=existing_doc.id,
            file_name=existing_doc.file_name,
            content_hash=existing_doc.content_hash,
            extension=existing_doc.extension,
            file_size=existing_doc.file_size or 0,
            status=DocumentStatus(existing_doc.status),
            is_duplicate=True,
            stream_name=existing_stream_name,
            stage_name=existing_stage_name,
            project_name=existing_project_name,
        )

    async def _extract_document(self, input_data: UploadFileInput) -> Any:
        """Извлекает текст и метаданные из загруженного файла."""
        return await self.document_processor.process_file(
            file_content=input_data.file_content,
            file_name=input_data.file_name,
            meta_info=input_data.meta_info or {},
        )

    async def _resolve_hierarchy(
        self, input_data: UploadFileInput
    ) -> tuple[Any, Optional[int], Optional[int]]:
        """Разрешает stream/stage/project и возвращает их идентификаторы."""
        stream = await self.stream_repository.get_by_name(input_data.stream_name)
        if not stream:
            raise ValueError(f"Stream '{input_data.stream_name}' not found. Please create it first.")

        stage_id = None
        if input_data.stage_name:
            stage = await self.stage_repository.get_by_name(stream.id, input_data.stage_name)
            if not stage:
                raise ValueError(
                    f"Stage '{input_data.stage_name}' not found in stream '{input_data.stream_name}'. "
                    "Please create it first."
                )
            stage_id = stage.id

        project_id = None
        if input_data.project_name:
            if not stage_id:
                raise ValueError("Cannot specify project without stage")
            project = await self.project_repository.get_by_name(stage_id, input_data.project_name)
            if not project:
                project = await self.project_repository.create(stage_id, input_data.project_name)
            project_id = project.id

        return stream, stage_id, project_id

    def _build_uploaded_entity(
        self, input_data: UploadFileInput, extracted: Any, content_hash: str
    ) -> UploadedDocument:
        """Создает UploadedDocument из extracted-данных и контекста запроса."""
        entity = UploadedDocument.from_extracted(
            extracted=extracted,
            content_hash=content_hash,
            stream_name=input_data.stream_name,
            stage_name=input_data.stage_name,
            project_name=input_data.project_name,
            meta_info=input_data.meta_info or {},
        )
        return entity

    def _prepare_entity_for_repository(self, entity: UploadedDocument) -> UploadedDocument:
        """Подготавливает entity к текущему контракту репозитория."""
        entity.document_type = None
        return entity

    async def _save_document(
        self,
        entity: UploadedDocument,
        stream_id: int,
        stage_id: Optional[int],
        project_id: Optional[int],
    ) -> Any:
        """Сохраняет документ через репозиторий."""
        return await self.document_repository.create_from_entity(
            entity,
            stream_id=stream_id,
            stage_id=stage_id,
            project_id=project_id,
        )

    def _build_created_output(self, doc: Any, input_data: UploadFileInput) -> UploadFileOutput:
        """Формирует output для нового (не дублирующего) документа."""
        return UploadFileOutput(
            document_id=doc.id,
            file_name=doc.file_name,
            content_hash=doc.content_hash,
            extension=doc.extension,
            file_size=doc.file_size or 0,
            is_duplicate=False,
            status=DocumentStatus(doc.status),
            stream_name=input_data.stream_name,
            stage_name=input_data.stage_name,
            project_name=input_data.project_name,
        )
