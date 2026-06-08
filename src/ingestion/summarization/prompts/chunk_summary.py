CHUNK_SUMMARY_SYSTEM = (
    "Ты — ассистент, который создаёт краткие резюме разделов документа. "
    "Пиши на том же языке, что и текст раздела. "
    "Резюме должно передать суть раздела так, чтобы читатель понял его содержание, "
    "не читая полный текст."
)


def build_chunk_summary_prompt(
    chunk_text: str,
    section_title: str | None = None,
) -> str:
    title_line = ""
    if section_title:
        title_line = f"Заголовок раздела: {section_title}\n"

    return (
        f"{CHUNK_SUMMARY_SYSTEM}\n\n"
        f"{title_line}"
        f"Текст раздела:\n"
        f"---\n"
        f"{chunk_text}\n"
        f"---\n\n"
        f"Напиши краткое резюме раздела в 1–2 предложения. "
        f"Отвечай только резюме, без преамбул и пояснений."
    )
