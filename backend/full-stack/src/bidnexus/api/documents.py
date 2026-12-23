import asyncio
from collections.abc import AsyncIterator
from threading import BoundedSemaphore
from typing import Annotated

from bidnexus_ai.documents import (
    MAX_PDF_BYTES,
    MAX_QUERY_CHARS,
    DocumentAnalysis,
    DocumentLimitExceeded,
    InvalidDocument,
    ParserBusy,
    Source,
    analyze_pdf,
    sample_pdf,
)
from fastapi import APIRouter, HTTPException, Query, Request, Response
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

MAX_REQUEST_BYTES = MAX_PDF_BYTES + 16 * 1024
UPLOAD_SLOTS = BoundedSemaphore(2)
router = APIRouter(prefix="/api/v1/demo/documents", tags=["demo-documents"])


class UploadLimitExceeded(MultiPartException):
    pass


class MemoryMultipartParser(MultiPartParser):
    # The stream check bounds file data before the parser can write a temporary file.
    spool_max_size = MAX_REQUEST_BYTES


async def limited_body(request: Request) -> AsyncIterator[bytes]:
    received = 0
    async with asyncio.timeout(10):
        async for chunk in request.stream():
            received += len(chunk)
            if received > MAX_REQUEST_BYTES:
                raise UploadLimitExceeded("Request is too large.")
            yield chunk


async def read_upload(request: Request) -> tuple[bytes, str]:
    content_type = request.headers.get("content-type", "").partition(";")[0].strip().lower()
    if content_type != "multipart/form-data":
        raise HTTPException(415, "Gửi tệp PDF bằng biểu mẫu multipart/form-data.")
    content_length = request.headers.get("content-length")
    if content_length is not None:
        if not content_length.isascii() or not content_length.isdecimal():
            raise HTTPException(400, "Kích thước yêu cầu không hợp lệ.")
        if len(content_length) > 10 or int(content_length) > MAX_REQUEST_BYTES:
            raise HTTPException(413, "PDF vượt giới hạn 5 MiB.")

    parser = MemoryMultipartParser(
        request.headers, limited_body(request), max_files=1, max_fields=1, max_part_size=800
    )
    try:
        form = await parser.parse()
    except UploadLimitExceeded:
        raise HTTPException(413, "PDF vượt giới hạn 5 MiB.") from None
    except MultiPartException:
        raise HTTPException(400, "Biểu mẫu PDF không hợp lệ.") from None
    except TimeoutError:
        raise HTTPException(408, "Hết thời gian nhận tệp PDF.") from None

    try:
        file = form.get("file")
        query = form.get("query", "")
        if not isinstance(file, UploadFile) or not isinstance(query, str):
            raise HTTPException(400, "Biểu mẫu cần một tệp PDF và truy vấn văn bản tùy chọn.")
        if set(form.keys()) - {"file", "query"} or len(query) > MAX_QUERY_CHARS:
            raise HTTPException(400, "Tham số tra cứu không hợp lệ hoặc vượt 200 ký tự.")
        media_type = (file.content_type or "").partition(";")[0].strip().lower()
        if media_type not in {"application/pdf", "application/octet-stream"}:
            raise HTTPException(415, "Chỉ hỗ trợ tệp PDF.")
        if file.size is None or file.size > MAX_PDF_BYTES:
            raise HTTPException(413, "PDF vượt giới hạn 5 MiB.")
        return await file.read(MAX_PDF_BYTES + 1), query
    finally:
        await form.close()


def parse_document(content: bytes, query: str, source: Source) -> DocumentAnalysis:
    try:
        return analyze_pdf(content, query, source)
    except InvalidDocument:
        raise HTTPException(400, "Tệp PDF hỏng, bị mã hóa hoặc không đọc được.") from None
    except DocumentLimitExceeded:
        raise HTTPException(413, "PDF vượt giới hạn kích thước hoặc thời gian phân tích.") from None
    except ParserBusy:
        raise HTTPException(503, "Bộ đọc PDF đang bận. Hãy thử lại.") from None


@router.post(
    "/analyze",
    response_model=DocumentAnalysis,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["file"],
                        "properties": {
                            "file": {"type": "string", "format": "binary"},
                            "query": {"type": "string", "maxLength": MAX_QUERY_CHARS},
                        },
                        "additionalProperties": False,
                    },
                },
            },
        },
    },
)
async def analyze_upload(request: Request, response: Response) -> DocumentAnalysis:
    if not UPLOAD_SLOTS.acquire(blocking=False):
        raise HTTPException(503, "Bộ đọc PDF đang bận. Hãy thử lại.")
    try:
        content, query = await read_upload(request)
        result = await run_in_threadpool(parse_document, content, query, "uploaded_pdf")
    finally:
        UPLOAD_SLOTS.release()
    response.headers["Cache-Control"] = "no-store"
    return result


@router.get("/sample", response_class=Response)
def download_sample() -> Response:
    return Response(
        content=sample_pdf(),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="bidnexus-synthetic-D.pdf"'},
    )


@router.get("/sample-analysis")
def analyze_sample(
    query: Annotated[str, Query(max_length=MAX_QUERY_CHARS)] = "",
) -> DocumentAnalysis:
    return parse_document(sample_pdf(), query, "synthetic_sample")
