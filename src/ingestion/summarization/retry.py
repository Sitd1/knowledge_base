import logging

from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    wait_random,
    before_sleep_log,
)

from src.shared.config.llm_config import llm_config

logger = logging.getLogger(__name__)


def llm_retry() -> AsyncRetrying:
    """Возвращает AsyncRetrying с exponential backoff + jitter для LLM-вызовов."""
    return AsyncRetrying(
        stop=stop_after_attempt(llm_config.retry_max_attempts),
        wait=(
            wait_exponential(
                min=llm_config.retry_min_wait_seconds,
                max=llm_config.retry_max_wait_seconds,
            )
            + wait_random(0, llm_config.retry_jitter_seconds)
        ),
        retry=retry_if_exception_type(Exception),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
