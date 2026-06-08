# tbd

class KnowledgeBaseException(Exception):
    """Базовое исключение для всего приложения"""
    pass

class DocumentNotFoundException(KnowledgeBaseException):
    """Документ не найден"""
    pass

class DocumentAlreadyExistsException(KnowledgeBaseException):
    """Документ уже существует"""
    pass

class EmbeddingServiceException(KnowledgeBaseException):
    """Ошибка сервиса эмбеддингов"""
    pass

class InvalidDocumentFormatException(KnowledgeBaseException):
    """Неподдерживаемый формат документа"""
    pass

class VectorSearchException(KnowledgeBaseException):
    """Ошибка поиска в векторном хранилище"""
    pass
