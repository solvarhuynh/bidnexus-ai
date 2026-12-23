"""VNPT SmartReader as an ``OCRProvider`` for pages without a text layer.

The official SmartReader API contract has not been published to the team yet. All knowledge of
the wire format lives in ``build_request`` and ``parse_response`` so it can be replaced in one
place once BTC shares the documentation. Until then the mapping below is a placeholder.
"""

import base64
import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from bidnexus_ai.documents import OCRProvider, ParsedPage

# Scanned HSMT are large (the 61-page TNH-1658-2026 scan is ~23 MB). Upper bound for one upload.
MAX_OCR_BYTES = 40 * 1024 * 1024
MAX_OCR_PAGES = 200
# OCR of a full scan outgrows documents.MAX_TEXT_CHARS (text-layer PDFs); ~6k chars x 61 pages.
MAX_OCR_TEXT_CHARS = 400_000
OCR_TIMEOUT_SECONDS = 120.0

Opener = Callable[..., Any]

class OCRNotConfigured(RuntimeError):
    """VNPT_SMARTREADER_URL or VNPT_SMARTREADER_TOKEN is missing or invalid."""

class OCRServiceError(RuntimeError):
    """SmartReader failed or returned an unexpected payload. Never carries the token."""

@dataclass(frozen=True)
class SmartReaderConfig:
    url: str
    token: str

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "SmartReaderConfig":
        env = os.environ if environ is None else environ
        url = env.get("VNPT_SMARTREADER_URL", "").strip()
        token = env.get("VNPT_SMARTREADER_TOKEN", "").strip()
        if not url or not token:
            raise OCRNotConfigured(
                "SmartReader OCR is not configured: set VNPT_SMARTREADER_URL and "
                "VNPT_SMARTREADER_TOKEN"
            )
        parsed = urlparse(url)
        local = parsed.hostname in {"localhost", "127.0.0.1"}
        if parsed.scheme != "https" and not (parsed.scheme == "http" and local):
            raise OCRNotConfigured("VNPT_SMARTREADER_URL must use https")
        return cls(url=url, token=token)

    def __repr__(self) -> str:
        return f"SmartReaderConfig(url={self.url!r}, token='***')"

def build_request(
    content: bytes, page_numbers: Sequence[int], config: SmartReaderConfig
) -> urllib.request.Request:
    """Map one OCR call to an HTTP request.

    TODO(BTC SmartReader docs): replace this placeholder body, auth header and endpoint path
    with the contract in the VNPT SmartReader documentation provided by the organisers.
    """
    body = {
        "file_type": "pdf",
        "file_base64": base64.b64encode(content).decode("ascii"),
        "pages": list(page_numbers),
    }
    return urllib.request.Request(
        config.url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.token}",
        },
        method="POST",
    )

def parse_response(payload: bytes, page_numbers: Sequence[int]) -> dict[int, str]:
    """Map a SmartReader reply to physical page number -> text.

    TODO(BTC SmartReader docs): the expected shape ``{"pages": [{"page_number", "text"}]}`` is
    a placeholder. Keep the guarantees: only requested pages, physical page numbers, str text.
    """
    try:
        data = json.loads(payload)
        pages = data["pages"]
    except (ValueError, KeyError, TypeError):
        raise OCRServiceError("SmartReader reply has no pages list") from None
    if not isinstance(pages, list):
        raise OCRServiceError("SmartReader reply has no pages list")
    wanted = set(page_numbers)
    texts: dict[int, str] = {}
    for item in pages:
        if not isinstance(item, Mapping):
            raise OCRServiceError("SmartReader page entry is not an object")
        number, text = item.get("page_number"), item.get("text")
        if not isinstance(number, int) or isinstance(number, bool) or not isinstance(text, str):
            raise OCRServiceError("SmartReader page entry has wrong types")
        if number in wanted:
            texts[number] = text
    return texts

class SmartReaderOCR:
    """``OCRProvider`` backed by VNPT SmartReader. Configure via env or an explicit config."""

    def __init__(
        self,
        config: SmartReaderConfig | None = None,
        *,
        opener: Opener | None = None,
        timeout: float = OCR_TIMEOUT_SECONDS,
    ) -> None:
        self.config = config or SmartReaderConfig.from_env()
        self.timeout = timeout
        self._open = opener or urllib.request.urlopen

    def extract_pages(self, content: bytes, page_numbers: Sequence[int]) -> Mapping[int, str]:
        numbers = sorted(set(page_numbers))
        if not numbers:
            return {}
        if any(number < 1 for number in numbers) or len(numbers) > MAX_OCR_PAGES:
            raise ValueError("page numbers must be 1-based and within the OCR page limit")
        if len(content) > MAX_OCR_BYTES:
            raise ValueError("document is larger than the OCR upload limit")
        request = build_request(content, numbers, self.config)
        try:
            with self._open(request, timeout=self.timeout) as response:
                payload = response.read()
        except urllib.error.HTTPError as exc:
            raise OCRServiceError(f"SmartReader HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise OCRServiceError("SmartReader request failed") from None
        return parse_response(payload, numbers)

def apply_ocr(
    pages: Sequence[ParsedPage], content: bytes, provider: OCRProvider
) -> list[ParsedPage]:
    """Fill ``needs_ocr`` pages with provider text; pages without usable text keep the flag."""
    missing = [page.page_number for page in pages if page.needs_ocr]
    if not missing:
        return list(pages)
    texts = provider.extract_pages(content, missing)
    total = sum(len(page.text) for page in pages if not page.needs_ocr)
    result = []
    for page in pages:
        text = texts.get(page.page_number) if page.needs_ocr else None
        if text is not None and any(char.isalnum() for char in text):
            total += len(text)
            if total > MAX_OCR_TEXT_CHARS:
                raise ValueError("OCR text exceeds the document text limit")
            page = ParsedPage(page_number=page.page_number, text=text, needs_ocr=False)
        result.append(page)
    return result
