from dataclasses import dataclass


def header_breadcrumb(headers) -> str | None:
    if not headers:
        return ''
    return " > ".join(headers.values())

@dataclass
class SearchFilters:
    stream_id: int | None = None
    project_id: int | None = None
    doc_ids: list[int] | None = None  # список, не один id

@dataclass
class ChildChunkResult:
    id: int
    text: str
    context: str
    parent_chunk_id: int
    doc_id: int

    @classmethod
    def from_row(cls, row) -> "ChildChunkResult":
        return cls(
            id=row.id,
            text=row.text,
            context=row.context,
            parent_chunk_id=row.parent_chunk_id,
            doc_id=row.doc_id,
        )


@dataclass
class ParentChunkResult:
    id: int
    text: str
    # summary: str
    # doc_id: int
    headers: str
    file_name: str
    # doc_source: str
    # context: str

    @classmethod
    def from_row(cls, row) -> "ParentChunkResult":
        headers_b = header_breadcrumb(row.headers)
        return cls(
            id=row.id,
            text=row.text,
            headers=headers_b,
            file_name=row.file_name
        )
