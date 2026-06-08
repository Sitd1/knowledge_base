# Шаблон одного чанка — то, что видит LLM внутри <context>
_CHUNK_TEMPLATE = """\
[Источник: {file_name} → {section_headres}]
{text}\
"""

def format_chunk(chunk) -> str:
    """Форматирует один ParentChunkResult в строку для контекста."""
    return _CHUNK_TEMPLATE.format(
        file_name=chunk.file_name or "Без названия",
        section_headres=chunk.headers or "Без раздела",
        text=chunk.text.strip(),
    )

def build_context_block(chunks: list) -> str:
    """Объединяет отформатированные чанки в единый блок."""
    formatted = [format_chunk(c) for c in chunks]
    return "\n\n---\n\n".join(formatted)
