from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from src.retrieve.generation.prompt_templates.system_prompt import RAG_SYSTEM_INSTRUCTION

# Шаблон человеческого сообщения — что получает LLM от "пользователя"
_HUMAN_TEMPLATE = """\
Контекст из базы знаний:

{context}

---

Вопрос: {query}
"""

def get_rag_chat_template() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([
        SystemMessagePromptTemplate.from_template(RAG_SYSTEM_INSTRUCTION),
        HumanMessagePromptTemplate.from_template(_HUMAN_TEMPLATE),
    ])