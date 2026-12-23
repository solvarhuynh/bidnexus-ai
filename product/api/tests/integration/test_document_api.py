from hashlib import sha256
from io import BytesIO

import pytest
from bidnexus_ai.documents import MAX_PAGES, MAX_PDF_BYTES
from bidnexus_api.api.documents import UPLOAD_SLOTS, router
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, NumberObject

PREFIX = "/api/v1/demo/documents"


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_sample_and_upload_include_page_evidence(client: TestClient) -> None:
    sample = client.get(f"{PREFIX}/sample")
    assert sample.status_code == 200
    assert sample.headers["content-type"] == "application/pdf"

    analysis = client.get(f"{PREFIX}/sample-analysis", params={"query": "similar contract"})
    assert analysis.status_code == 200
    result = analysis.json()
    assert result["source"] == "synthetic_sample"
    assert result["synthetic"] is True
    assert result["file_hash"] == sha256(sample.content).hexdigest()
    assert [page["page_number"] for page in result["pages"]] == [1, 2]
    assert result["needs_ocr"] is False
    assert result["matches"][0]["page_number"] == 1
    assert any(
        suggestion["category"] == "experience"
        and suggestion["verification_status"] == "UNVERIFIED"
        for suggestion in result["suggestions"]
    )
    for chunk in result["chunks"]:
        page = result["pages"][chunk["page_number"] - 1]
        assert page["text"][chunk["start_offset"] : chunk["end_offset"]] == chunk["text"]

    upload = client.post(
        f"{PREFIX}/analyze",
        files={"file": ("case-D.pdf", sample.content, "application/pdf")},
        data={"query": "floor scrubbers"},
    )
    assert upload.status_code == 200
    assert upload.headers["cache-control"] == "no-store"
    assert upload.json()["synthetic"] is None
    assert upload.json()["file_hash"] == result["file_hash"]
    assert upload.json()["matches"][0]["page_number"] == 2


def test_image_only_pdf_marks_ocr_without_inventing_text(client: TestClient) -> None:
    writer = PdfWriter()
    page = writer.add_blank_page(width=120, height=120)
    image = DecodedStreamObject()
    image.set_data(b"\x00\xff\xff\x00")
    image.update(
        {
            NameObject("/Type"): NameObject("/XObject"),
            NameObject("/Subtype"): NameObject("/Image"),
            NameObject("/ColorSpace"): NameObject("/DeviceGray"),
            NameObject("/BitsPerComponent"): NumberObject(8),
            NameObject("/Width"): NumberObject(2),
            NameObject("/Height"): NumberObject(2),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/XObject"): DictionaryObject({NameObject("/Im0"): image})}
    )
    stream = DecodedStreamObject()
    stream.set_data(b"q 100 0 0 100 10 10 cm /Im0 Do Q")
    page.replace_contents(stream)
    content = BytesIO()
    writer.write(content)

    response = client.post(
        f"{PREFIX}/analyze", files={"file": ("scan.pdf", content.getvalue(), "application/pdf")}
    )

    assert response.status_code == 200
    result = response.json()
    assert result["needs_ocr"] is True
    assert result["pages"] == [{"page_number": 1, "text": "", "needs_ocr": True}]
    assert result["chunks"] == result["suggestions"] == result["matches"] == []


@pytest.mark.parametrize(
    ("content", "media_type", "status"),
    [(b"not a PDF", "application/pdf", 400), (b"data", "text/plain", 415)],
)
def test_upload_rejects_unsupported_and_invalid_pdf(
    client: TestClient, content: bytes, media_type: str, status: int
) -> None:
    response = client.post(f"{PREFIX}/analyze", files={"file": ("upload.pdf", content, media_type)})
    assert response.status_code == status
    assert "upload.pdf" not in response.text


def test_upload_rejects_oversize_and_page_limit(client: TestClient) -> None:
    large = client.post(
        f"{PREFIX}/analyze",
        files={"file": ("big.pdf", b"x" * (MAX_PDF_BYTES + 1), "application/pdf")},
    )
    assert large.status_code == 413

    writer = PdfWriter()
    for _ in range(MAX_PAGES + 1):
        writer.add_blank_page(width=120, height=120)
    content = BytesIO()
    writer.write(content)
    pages = client.post(
        f"{PREFIX}/analyze", files={"file": ("pages.pdf", content.getvalue(), "application/pdf")}
    )
    assert pages.status_code == 413


def test_upload_rejects_extra_file_and_long_query(client: TestClient) -> None:
    sample = client.get(f"{PREFIX}/sample").content
    file = ("upload.pdf", sample, "application/pdf")
    duplicate = client.post(f"{PREFIX}/analyze", files=[("file", file), ("file", file)])
    assert duplicate.status_code == 400
    long_query = client.post(f"{PREFIX}/analyze", files={"file": file}, data={"query": "a" * 201})
    assert long_query.status_code == 400


def test_upload_rejects_requests_when_both_slots_are_busy(client: TestClient) -> None:
    with UPLOAD_SLOTS, UPLOAD_SLOTS:
        response = client.post(f"{PREFIX}/analyze")
    assert response.status_code == 503
