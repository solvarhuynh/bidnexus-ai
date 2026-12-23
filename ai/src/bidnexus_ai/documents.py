"""Local PDF evidence and keyword retrieval for the demo workspace."""

import json
import os
import re
import subprocess
import sys
import unicodedata
from collections.abc import Mapping, Sequence
from hashlib import sha256
from io import BytesIO
from threading import BoundedSemaphore
from typing import Literal, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from bidnexus_contracts.models import Sha256, VerificationStatus
from bidnexus_contracts.requirements import RequirementType, VerifiedRequirement
from pydantic import BaseModel, PositiveInt

MAX_PDF_BYTES = 5 * 1024 * 1024
MAX_PAGES = 60
MAX_TEXT_CHARS = 120_000
MAX_QUERY_CHARS = 200
PARSER_TIMEOUT_SECONDS = 4
CHUNK_SIZE = 700
CHUNK_OVERLAP = 80
PARSER_SLOTS = BoundedSemaphore(2)
MAX_REQUIREMENTS = 60

Source = Literal["uploaded_pdf", "synthetic_sample"]


class InvalidDocument(ValueError):
    """PDF cannot be read by the local parser."""


class DocumentLimitExceeded(ValueError):
    """PDF crossed a size or processing limit."""


class ParserBusy(RuntimeError):
    """All parser processes are already in use."""


class OCRProvider(Protocol):
    """Boundary for an authorized OCR provider that preserves physical page numbers."""

    def extract_pages(
        self, content: bytes, page_numbers: Sequence[int]
    ) -> Mapping[int, str]: ...


class ParsedPage(BaseModel):
    page_number: PositiveInt
    text: str
    needs_ocr: bool


class EvidenceChunk(BaseModel):
    chunk_id: UUID
    document_id: UUID
    page_number: PositiveInt
    text: str
    start_offset: int
    end_offset: int
    source: Source
    version: Literal[1] = 1


class EvidenceSnippet(BaseModel):
    chunk_id: UUID
    page_number: PositiveInt
    excerpt: str


class KeywordSuggestion(BaseModel):
    category: str
    verification_status: Literal[VerificationStatus.UNVERIFIED] = VerificationStatus.UNVERIFIED
    evidence: EvidenceSnippet


class SearchMatch(BaseModel):
    chunk_id: UUID
    page_number: PositiveInt
    text: str
    score: PositiveInt


class DocumentAnalysis(BaseModel):
    document_id: UUID
    file_hash: Sha256
    version: Literal[1] = 1
    source: Source
    synthetic: Literal[True] | None
    method: Literal["keyword_baseline"] = "keyword_baseline"
    needs_ocr: bool
    pages: list[ParsedPage]
    chunks: list[EvidenceChunk]
    suggestions: list[KeywordSuggestion]
    matches: list[SearchMatch]


KEYWORDS = {
    "personnel": ("nhan su", "nhan vien", "lao dong", "personnel", "staff"),
    "experience": (
        "hop dong tuong tu", "kinh nghiem", "similar contract", "similar completed contract",
        "experience",
    ),
    "equipment": ("thiet bi", "may moc", "equipment", "machinery"),
    "certification": ("chung chi", "chung nhan", "certificate", "certification"),
    "financial": ("doanh thu", "bao dam du thau", "tai chinh", "revenue", "financial"),
    "schedule": ("tien do", "thoi han", "schedule", "deadline"),
}


def normalize(text: str) -> str:
    folded = unicodedata.normalize("NFD", text.casefold()).replace("đ", "d")
    return "".join(char for char in folded if not unicodedata.combining(char))


def terms(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", normalize(text))


CLAUSE_UNITS: dict[RequirementType, tuple[str, str]] = {
    "personnel": ("person", r"staff|persons?|people|workers?|nhan vien|nguoi|lao dong"),
    "equipment": ("equipment_unit", r"equipment units?|machines?|thiet bi|may"),
    "similar_contracts": (
        "contract",
        r"(?:(?:similar (?:completed )?)?contracts?|hop dong(?: tuong tu)?)",
    ),
    "certification": ("certificate", r"certificates?|certifications?|chung chi"),
    "working_schedule": ("hour", r"hours?|gio"),
    "contract_duration": ("week", r"weeks?|tuan"),
    "service_quality": ("hour", r"hours?|gio"),
    "financial": ("vnd", r"vnd|dong"),
}
CLAUSE_MARKERS: dict[RequirementType, tuple[str, ...]] = {
    "personnel": KEYWORDS["personnel"] + ("workers", "nguoi lao dong"),
    "equipment": KEYWORDS["equipment"],
    "similar_contracts": KEYWORDS["experience"],
    "certification": KEYWORDS["certification"],
    "working_schedule": ("working schedule", "working hours", "lich lam viec", "gio lam viec"),
    "contract_duration": ("contract duration", "contract term", "thoi han hop dong"),
    "service_quality": ("service quality", "sla", "chat luong dich vu", "muc dich vu"),
    "financial": KEYWORDS["financial"],
}
MINIMUMS = r"at least|no fewer than|minimum(?: of)?|toi thieu|it nhat|khong it hon"
MAXIMUMS = r"at most|no more than|maximum(?: of)?|toi da|khong qua"
EXACT = r"exactly|dung|chinh xac"
MANDATORY_TEXT = re.compile(r"\b(?:must|shall|required|bat buoc|phai|yeu cau)\b")


def extract_requirements(
    analysis: DocumentAnalysis,
    *,
    tender_id: str,
    document_id: UUID,
    document_version: int,
) -> list[VerifiedRequirement]:
    """Suggest explicit line-level clauses. Reviewers own completeness and meaning."""
    requirements = []
    for page in analysis.pages:
        seen: set[tuple[str, RequirementType]] = set()
        for index, line in enumerate(page.text.splitlines()):
            excerpt = line.strip()[:2000].rstrip()
            folded = " ".join(terms(excerpt))
            categories = [
                category
                for category, markers in CLAUSE_MARKERS.items()
                if any(f" {marker} " in f" {folded} " for marker in markers)
            ]
            if not categories and MANDATORY_TEXT.search(folded):
                categories = ["other"]
            for category in categories:
                key = (excerpt, category)
                if key in seen:
                    continue
                seen.add(key)
                requirements.append(
                    make_suggestion(
                        excerpt, category, document_id, tender_id, document_version,
                        page.page_number, index,
                    )
                )
                if len(requirements) == MAX_REQUIREMENTS:
                    return requirements
    return requirements


def make_suggestion(
    excerpt: str,
    category: RequirementType,
    document_id: UUID,
    tender_id: str,
    document_version: int,
    page_number: int,
    line_index: int,
) -> VerifiedRequirement:
    fields = {}
    if category in CLAUSE_UNITS:
        unit, units = CLAUSE_UNITS[category]
        # Keep punctuation for quantities, so "100,000 VND" cannot become "000 VND".
        text = normalize(excerpt)
        matches = list(
            re.finditer(
                rf"\b(?P<op>{MINIMUMS}|{MAXIMUMS}|{EXACT})\s*:?\s*"
                rf"(?P<amount>[0-9]+|one)\s+(?:{units})\b",
                text,
            )
        )
        if len(matches) == 1:
            match = matches[0]
            operator = match["op"]
            value = match["amount"]
            if value == "one" or len(value) <= 12:
                fields["operator"] = (
                    "gte" if re.fullmatch(MINIMUMS, operator) else
                    "lte" if re.fullmatch(MAXIMUMS, operator) else "eq"
                )
                fields["threshold"] = 1 if value == "one" else int(value)
                fields["unit"] = unit
        if re.search(r"\b(?:aggregate|cong gop)\b", text):
            fields["applicability"] = "AGGREGATE"
        if re.search(r"\b(?:per member|tung thanh vien|moi thanh vien)\b", text):
            fields["applicability"] = "PER_MEMBER"
    return VerifiedRequirement(
        requirement_id=str(uuid5(document_id, f"{page_number}:{line_index}:{category}")),
        tender_id=tender_id,
        document_id=str(document_id),
        document_version=document_version,
        page_number=page_number,
        evidence_text=excerpt,
        requirement_type=category,
        **fields,
    )


def chunk_page(page: ParsedPage, document_id: UUID, source: Source) -> list[EvidenceChunk]:
    chunks = []
    start = 0
    while start < len(page.text):
        limit = min(start + CHUNK_SIZE, len(page.text))
        end = limit
        if limit < len(page.text):
            boundary = max(
                page.text.rfind(" ", limit - 100, limit),
                page.text.rfind("\n", limit - 100, limit),
            )
            if boundary >= 0:
                end = boundary + 1
        excerpt = page.text[start:end]
        if excerpt.strip():
            chunks.append(
                EvidenceChunk(
                    chunk_id=uuid5(document_id, f"{page.page_number}:{start}:{end}"),
                    document_id=document_id,
                    page_number=page.page_number,
                    text=excerpt,
                    start_offset=start,
                    end_offset=end,
                    source=source,
                )
            )
        if end == len(page.text):
            break
        start = end - CHUNK_OVERLAP
    return chunks


def suggest_keywords(chunks: list[EvidenceChunk]) -> list[KeywordSuggestion]:
    suggestions = []
    for chunk in chunks:
        normalized_words = f" {' '.join(terms(chunk.text))} "
        for category, keywords in KEYWORDS.items():
            if any(f" {keyword} " in normalized_words for keyword in keywords):
                suggestions.append(
                    KeywordSuggestion(
                        category=category,
                        evidence=EvidenceSnippet(
                            chunk_id=chunk.chunk_id,
                            page_number=chunk.page_number,
                            excerpt=chunk.text,
                        ),
                    )
                )
            if len(suggestions) == 40:
                return suggestions
    return suggestions


def retrieve(chunks: list[EvidenceChunk], query: str) -> list[SearchMatch]:
    query_terms = set(terms(query))
    if not query_terms:
        return []
    matches = []
    for chunk in chunks:
        score = len(query_terms.intersection(terms(chunk.text)))
        if score:
            matches.append(
                SearchMatch(
                    chunk_id=chunk.chunk_id,
                    page_number=chunk.page_number,
                    text=chunk.text,
                    score=score,
                )
            )
    return sorted(matches, key=lambda match: -match.score)[:10]


def analyze_pdf(
    content: bytes, query: str = "", source: Source = "uploaded_pdf"
) -> DocumentAnalysis:
    if len(content) > MAX_PDF_BYTES:
        raise DocumentLimitExceeded
    if not content.startswith(b"%PDF-"):
        raise InvalidDocument
    if not PARSER_SLOTS.acquire(blocking=False):
        raise ParserBusy
    # Windows needs these two system values for normal runtime loading. Do not pass app secrets.
    environment = {
        name: os.environ[name] for name in ("SystemRoot", "WINDIR") if name in os.environ
    }
    try:
        parsed = subprocess.run(
            [sys.executable, "-I", "-m", "bidnexus_ai.documents"],
            input=content,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=PARSER_TIMEOUT_SECONDS,
            env=environment,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise DocumentLimitExceeded from None
    except OSError:
        raise ParserBusy from None
    finally:
        PARSER_SLOTS.release()
    if parsed.returncode == 2:
        raise DocumentLimitExceeded
    if parsed.returncode:
        raise InvalidDocument

    file_hash = sha256(content).hexdigest()
    document_id = uuid5(NAMESPACE_URL, f"bidnexus:pdf:{source}:{file_hash}")
    pages = [ParsedPage.model_validate(page) for page in json.loads(parsed.stdout)]
    chunks = [chunk for page in pages for chunk in chunk_page(page, document_id, source)]
    return DocumentAnalysis(
        document_id=document_id,
        file_hash=file_hash,
        source=source,
        synthetic=True if source == "synthetic_sample" else None,
        needs_ocr=any(page.needs_ocr for page in pages),
        pages=pages,
        chunks=chunks,
        suggestions=suggest_keywords(chunks),
        matches=retrieve(chunks, query),
    )


def read_pages(content: bytes) -> list[ParsedPage]:
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(content))
    if reader.is_encrypted or not reader.pages:
        raise InvalidDocument
    if len(reader.pages) > MAX_PAGES:
        raise DocumentLimitExceeded

    pages = []
    total_chars = 0
    for page_number, page in enumerate(reader.pages, 1):
        page_text = page.extract_text() or ""
        total_chars += len(page_text)
        if total_chars > MAX_TEXT_CHARS:
            raise DocumentLimitExceeded
        pages.append(
            ParsedPage(
                page_number=page_number,
                text=page_text,
                needs_ocr=not any(char.isalnum() for char in page_text),
            )
        )
    return pages


def worker() -> int:
    if sys.platform.startswith("linux"):
        import resource

        memory_limit = 512 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory_limit, memory_limit))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    try:
        pages = read_pages(sys.stdin.buffer.read(MAX_PDF_BYTES + 1))
        sys.stdout.write(json.dumps([page.model_dump() for page in pages], ensure_ascii=True))
    except (DocumentLimitExceeded, MemoryError):
        return 2
    return 0


def sample_pdf() -> bytes:
    """Build an authored two-page synthetic PDF with standard Type 1 fonts."""
    page_lines = (
        (
            "Synthetic Tender D - Facility cleaning",
            "Personnel: provide at least 15 staff.",
            "Experience: provide at least one similar completed contract.",
        ),
        (
            "Synthetic Tender D - Submission conditions",
            "Equipment: include industrial vacuums and floor scrubbers.",
            "Certificate: include the site safety certificate.",
            "Schedule: provide a service plan for each site.",
        ),
    )
    return _two_page_pdf(page_lines)


def sample_tender_pdf(staff: int = 6) -> bytes:
    """Create a synthetic cleaning tender with explicit, reviewable conditions."""
    return _two_page_pdf(
        (
            (
                "SYNTHETIC - Facility cleaning tender",
                f"Personnel: at least {staff} staff, aggregate.",
                "Equipment: at least 2 equipment units, aggregate.",
                "Experience: at least 1 similar completed contract, aggregate.",
            ),
            (
                "SYNTHETIC - Operating conditions",
                "Contract duration: exactly 2 weeks, aggregate.",
                "Working schedule: exactly 40 hours per week, aggregate.",
                "Service quality: at most 40 hours to complete weekly work, aggregate.",
            ),
        )
    )


def _two_page_pdf(page_lines: tuple[tuple[str, ...], tuple[str, ...]]) -> bytes:
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [4 0 R 6 0 R] /Count 2 >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for lines in page_lines:
        stream_ref = len(objects) + 2
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 3 0 R >> >> "
            + f"/Contents {stream_ref} 0 R >>".encode("ascii")
        )
        text_commands = "\nT*\n".join(f"({line}) Tj" for line in lines)
        stream = f"BT /F1 13 Tf 18 TL 55 760 Td\n{text_commands}\nET\n".encode("ascii")
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"endstream")

    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for index, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010} 00000 n \n".encode())
    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    )
    return bytes(pdf)


if __name__ == "__main__":
    raise SystemExit(worker())
