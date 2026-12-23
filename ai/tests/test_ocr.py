import base64
import io
import json
import urllib.error

import pytest
from bidnexus_ai.documents import OCRProvider, ParsedPage
from bidnexus_ai.ocr import (
    OCRNotConfigured,
    OCRServiceError,
    SmartReaderConfig,
    SmartReaderOCR,
    apply_ocr,
    parse_response,
)

ENV = {"VNPT_SMARTREADER_URL": "https://ocr.example.test/v1", "VNPT_SMARTREADER_TOKEN": "tok-1"}

class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

def fake_opener(reply: dict, calls: list):
    def opener(request, timeout):
        calls.append(request)
        return FakeResponse(json.dumps(reply).encode())

    return opener

def test_missing_or_insecure_configuration_fails_clearly(monkeypatch) -> None:
    monkeypatch.delenv("VNPT_SMARTREADER_URL", raising=False)
    monkeypatch.delenv("VNPT_SMARTREADER_TOKEN", raising=False)
    with pytest.raises(OCRNotConfigured, match="VNPT_SMARTREADER_URL"):
        SmartReaderOCR()
    with pytest.raises(OCRNotConfigured, match="https"):
        SmartReaderConfig.from_env({**ENV, "VNPT_SMARTREADER_URL": "http://ocr.example.test"})
    assert SmartReaderConfig.from_env({**ENV, "VNPT_SMARTREADER_URL": "http://localhost:9"})
    assert "tok-1" not in repr(SmartReaderConfig.from_env(ENV))

def test_smartreader_maps_requested_physical_pages_only(monkeypatch) -> None:
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    calls: list = []
    reply = {"pages": [
        {"page_number": 15, "text": "Hợp đồng tương tự đã hoặc đang thực hiện"},
        {"page_number": 42, "text": "có mặt không quá 30 phút"},
        {"page_number": 99, "text": "not requested"},
    ]}
    provider = SmartReaderOCR(opener=fake_opener(reply, calls))
    typed: OCRProvider = provider  # structural check for type checkers
    assert callable(typed.extract_pages)

    texts = provider.extract_pages(b"%PDF-1.4 scan", [42, 15, 42])

    assert texts == {15: reply["pages"][0]["text"], 42: reply["pages"][1]["text"]}
    request = calls[0]
    assert request.full_url == ENV["VNPT_SMARTREADER_URL"]
    assert request.get_header("Authorization") == "Bearer tok-1"
    body = json.loads(request.data)
    assert body["pages"] == [15, 42]
    assert base64.b64decode(body["file_base64"]) == b"%PDF-1.4 scan"

def test_service_errors_do_not_leak_the_token() -> None:
    config = SmartReaderConfig(url=ENV["VNPT_SMARTREADER_URL"], token="tok-secret")

    def denied(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 401, "tok-secret", {}, None)

    def offline(request, timeout):
        raise urllib.error.URLError("tok-secret")

    for opener in (denied, offline):
        with pytest.raises(OCRServiceError) as error:
            SmartReaderOCR(config, opener=opener).extract_pages(b"%PDF", [1])
        assert "tok-secret" not in str(error.value)

    for payload in (b"not json", b'{"pages": "x"}', b'{"pages": [{"page_number": "1"}]}'):
        with pytest.raises(OCRServiceError):
            parse_response(payload, [1])

    with pytest.raises(ValueError):
        SmartReaderOCR(config, opener=denied).extract_pages(b"%PDF", [0])
    assert SmartReaderOCR(config, opener=denied).extract_pages(b"%PDF", []) == {}

def test_apply_ocr_fills_only_scanned_pages_and_keeps_blank_results_flagged() -> None:
    pages = [
        ParsedPage(page_number=1, text="", needs_ocr=True),
        ParsedPage(page_number=2, text="1658/QĐ-TNH\n", needs_ocr=False),
        ParsedPage(page_number=3, text="", needs_ocr=True),
    ]

    class Fake:
        def __init__(self):
            self.asked = None

        def extract_pages(self, content, page_numbers):
            self.asked = list(page_numbers)
            return {1: "Nhân sự: tối thiểu 12 người", 2: "overwrite?", 3: "  \n"}

    fake = Fake()
    result = apply_ocr(pages, b"%PDF", fake)

    assert fake.asked == [1, 3]
    assert [(page.page_number, page.needs_ocr) for page in result] == [
        (1, False), (2, False), (3, True),
    ]
    assert result[1].text == "1658/QĐ-TNH\n"
    assert result[0].text == "Nhân sự: tối thiểu 12 người"
