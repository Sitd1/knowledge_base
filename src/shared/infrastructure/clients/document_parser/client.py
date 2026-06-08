from pathlib import Path
from typing import Any

import httpx
import logging
import random
import time

from src.shared.config import document_parser_config

logger = logging.getLogger(__name__)


class DocumentParserClientError(Exception):
    """Remote parser error with policy metadata for fallback decisions."""

    def __init__(
        self,
        message: str,
        *,
        reason: str,
        recoverable: bool,
        status_code: int | None = None,
        endpoint: str | None = None,
    ):
        super().__init__(message)
        self.reason = reason
        self.recoverable = recoverable
        self.status_code = status_code
        self.endpoint = endpoint


class DocumentParserClient:
    """
    Thin HTTP client for external document parser service.
    """

    def __init__(self):
        self._base_url = document_parser_config.url.rstrip("/")
        self._endpoint = document_parser_config.endpoint.lstrip("/")
        self._timeout = httpx.Timeout(
            connect=document_parser_config.connect_timeout_seconds,
            read=document_parser_config.read_timeout_seconds,
            write=document_parser_config.write_timeout_seconds,
            pool=document_parser_config.pool_timeout_seconds,
        )
        self._max_retries = document_parser_config.max_retries
        self._retry_base_delay_seconds = document_parser_config.retry_base_delay_seconds
        self._retry_max_delay_seconds = document_parser_config.retry_max_delay_seconds
        self._retry_jitter_seconds = document_parser_config.retry_jitter_seconds

    @property
    def endpoint(self) -> str:
        return f"{self._base_url}/{self._endpoint}" if self._base_url else self._endpoint

    def convert_file(self, file_path: str) -> str:
        url = self.endpoint
        file_name = Path(file_path).name
        max_attempts = self._max_retries + 1

        for attempt in range(1, max_attempts + 1):
            started_at = time.perf_counter()
            try:
                with open(file_path, "rb") as source_file:
                    files = [("files", (file_name, source_file, "application/octet-stream"))]
                    with httpx.Client(timeout=self._timeout) as client:
                        response = client.post(url, files=files)
            except OSError as exc:
                raise DocumentParserClientError(
                    f"Cannot read input file '{file_name}' for remote parser: {exc}",
                    reason="local_file_read_error",
                    recoverable=False,
                    endpoint=url,
                ) from exc
            except httpx.TimeoutException as exc:
                error = self._timeout_error(exc, file_name=file_name, endpoint=url)
                self._log_retryable_error(error, file_name=file_name, attempt=attempt, max_attempts=max_attempts, started_at=started_at)
                if self._should_retry(error, attempt, max_attempts):
                    self._sleep_before_retry(attempt)
                    continue
                raise error from exc
            except httpx.HTTPError as exc:
                error = self._request_error(exc, file_name=file_name, endpoint=url)
                self._log_retryable_error(error, file_name=file_name, attempt=attempt, max_attempts=max_attempts, started_at=started_at)
                if self._should_retry(error, attempt, max_attempts):
                    self._sleep_before_retry(attempt)
                    continue
                raise error from exc

            if response.status_code >= 400:
                body_preview = response.text[:300]
                recoverable = response.status_code >= 500 or response.status_code == 429
                error = DocumentParserClientError(
                    f"Doc parser returned HTTP {response.status_code} for '{file_name}': {body_preview}",
                    reason="http_status_error",
                    recoverable=recoverable,
                    status_code=response.status_code,
                    endpoint=url,
                )
                self._log_retryable_error(error, file_name=file_name, attempt=attempt, max_attempts=max_attempts, started_at=started_at)
                if self._should_retry(error, attempt, max_attempts):
                    self._sleep_before_retry(attempt)
                    continue
                raise error

            try:
                payload = response.json()
            except ValueError as exc:
                error = DocumentParserClientError(
                    f"Doc parser returned non-JSON response for '{file_name}'",
                    reason="invalid_json",
                    recoverable=True,
                    status_code=response.status_code,
                    endpoint=url,
                )
                self._log_retryable_error(error, file_name=file_name, attempt=attempt, max_attempts=max_attempts, started_at=started_at)
                raise error from exc

            markdown = self._extract_markdown(payload)
            if not markdown.strip():
                error = DocumentParserClientError(
                    f"Doc parser returned empty markdown for '{file_name}'",
                    reason="empty_markdown",
                    recoverable=True,
                    status_code=response.status_code,
                    endpoint=url,
                )
                self._log_retryable_error(error, file_name=file_name, attempt=attempt, max_attempts=max_attempts, started_at=started_at)
                raise error

            elapsed_ms = (time.perf_counter() - started_at) * 1000
            logger.info(
                "Doc parser request succeeded file=%s status_code=%s endpoint=%s elapsed_ms=%.1f attempt=%s/%s",
                file_name,
                response.status_code,
                url,
                elapsed_ms,
                attempt,
                max_attempts,
            )
            return markdown

        raise DocumentParserClientError(
            f"Doc parser request exhausted retries for '{file_name}'",
            reason="request_error",
            recoverable=True,
            endpoint=url,
        )

    def _extract_markdown(self, payload: Any) -> str:
        if isinstance(payload, str):
            return payload

        if not isinstance(payload, dict):
            raise DocumentParserClientError(
                f"Unexpected response schema type: {type(payload).__name__}",
                reason="invalid_schema",
                recoverable=True,
                endpoint=self.endpoint,
            )

        # Common flat response shapes from converter services.
        for key in ("markdown", "content_markdown", "text", "content"):
            value = payload.get(key)
            if isinstance(value, str):
                return value

        # Docling API shape:
        # {
        #   "document": {"md_content": "...", "text_content": "...", ...},
        #   "status": "...",
        #   ...
        # }
        document = payload.get("document")
        if isinstance(document, dict):
            for key in ("md_content", "text_content", "html_content", "doctags_content"):
                value = document.get(key)
                if isinstance(value, str):
                    return value

        result = payload.get("result")
        if isinstance(result, dict):
            value = result.get("markdown")
            if isinstance(value, str):
                return value

        data = payload.get("data")
        if isinstance(data, dict):
            value = data.get("markdown")
            if isinstance(value, str):
                return value

        raise DocumentParserClientError(
            "Markdown field was not found in parser response",
            reason="markdown_not_found",
            recoverable=True,
            endpoint=self.endpoint,
        )

    def _timeout_error(
        self,
        exc: httpx.TimeoutException,
        *,
        file_name: str,
        endpoint: str,
    ) -> DocumentParserClientError:
        if isinstance(exc, httpx.ConnectTimeout):
            reason = "connect_timeout"
        elif isinstance(exc, httpx.ReadTimeout):
            reason = "read_timeout"
        elif isinstance(exc, httpx.WriteTimeout):
            reason = "write_timeout"
        elif isinstance(exc, httpx.PoolTimeout):
            reason = "pool_timeout"
        else:
            reason = "timeout"

        return DocumentParserClientError(
            f"Doc parser request timed out for '{file_name}': {exc}",
            reason=reason,
            recoverable=True,
            endpoint=endpoint,
        )

    def _request_error(
        self,
        exc: httpx.HTTPError,
        *,
        file_name: str,
        endpoint: str,
    ) -> DocumentParserClientError:
        message = str(exc).lower()
        if isinstance(exc, httpx.ConnectError):
            reason = "connection_refused" if "connection refused" in message else "connect_error"
        elif isinstance(exc, httpx.RemoteProtocolError):
            reason = "remote_disconnect"
        elif isinstance(exc, httpx.NetworkError):
            reason = "network_error"
        elif isinstance(exc, httpx.ProtocolError):
            reason = "protocol_error"
        else:
            reason = "request_error"

        return DocumentParserClientError(
            f"Doc parser request failed for '{file_name}': {exc}",
            reason=reason,
            recoverable=True,
            endpoint=endpoint,
        )

    def _should_retry(self, error: DocumentParserClientError, attempt: int, max_attempts: int) -> bool:
        if attempt >= max_attempts:
            return False
        if not error.recoverable:
            return False
        if error.reason == "http_status_error":
            return error.status_code in (429, 500, 502, 503, 504)
        return error.reason in {
            "connect_timeout",
            "read_timeout",
            "write_timeout",
            "pool_timeout",
            "timeout",
            "connection_refused",
            "connect_error",
            "network_error",
            "remote_disconnect",
            "protocol_error",
            "request_error",
        }

    def _sleep_before_retry(self, attempt: int) -> None:
        base_delay = self._retry_base_delay_seconds * (2 ** (attempt - 1))
        bounded_delay = min(base_delay, self._retry_max_delay_seconds)
        jitter = random.uniform(0, self._retry_jitter_seconds)
        time.sleep(bounded_delay + jitter)

    def _log_retryable_error(
        self,
        error: DocumentParserClientError,
        *,
        file_name: str,
        attempt: int,
        max_attempts: int,
        started_at: float,
    ) -> None:
        elapsed_ms = (time.perf_counter() - started_at) * 1000
        retrying = self._should_retry(error, attempt, max_attempts)
        log_level = logging.WARNING if retrying else logging.ERROR
        logger.log(
            log_level,
            (
                "Doc parser request failed file=%s reason=%s status_code=%s endpoint=%s "
                "elapsed_ms=%.1f attempt=%s/%s retrying=%s error=%s"
            ),
            file_name,
            error.reason,
            error.status_code,
            error.endpoint,
            elapsed_ms,
            attempt,
            max_attempts,
            retrying,
            str(error),
        )
