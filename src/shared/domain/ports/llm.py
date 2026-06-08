"""Порт LLM-клиента. Низкоуровневый: chat completion без tools/streaming."""

from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class Message:
    role: Literal["system", "user", "assistant"]
    content: str


class LLM(Protocol):
    async def complete(self, messages: list[Message]) -> str: ...
