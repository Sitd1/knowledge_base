def build_chunk_context_prompt(
    document_summary: str,
    parent_section_title: str | None,
    parent_text: str,
    child_text: str,
    header_breadcrumb: str | None = None,
) -> str:
    section_header = parent_section_title or "Untitled section"

    breadcrumb_line = ""
    if header_breadcrumb:
        breadcrumb_line = f"Section path: {header_breadcrumb}\n"

    return (
        f"<document_summary>\n"
        f"{document_summary}\n"
        f"</document_summary>\n"
        f"<section>\n"
        f"{breadcrumb_line}"
        f"{section_header}: {parent_text}\n"
        f"</section>\n"
        f"Here is the chunk we want to situate within the document and its section:\n"
        f"<chunk>\n"
        f"{child_text}\n"
        f"</chunk>\n"
        f"Please give a short succinct context to situate this chunk within the overall "
        f"document for the purposes of improving search retrieval of the chunk. "
        f"Answer only with the succinct context and nothing else."
    )
