import json
import runpy
from itertools import pairwise
from pathlib import Path
from uuid import uuid4

from bidnexus_ai.documents import ParsedPage, chunk_page, retrieve, suggest_keywords
from bidnexus_contracts.models import Provenance


def test_chunks_preserve_unicode_page_offsets_and_evidence() -> None:
    document_id = uuid4()
    text = "  " + "Nội dung hồ sơ kỹ thuật. " * 60 + "Điều kiện nhân sự và thiết bị.\n"
    page = ParsedPage(page_number=2, text=text, needs_ocr=False)

    chunks = chunk_page(page, document_id, "uploaded_pdf")

    assert len(chunks) > 2
    for chunk in chunks:
        assert chunk.document_id == document_id
        assert chunk.page_number == 2
        assert chunk.version == 1
        assert chunk.text == text[chunk.start_offset : chunk.end_offset]
    assert chunks[0].start_offset == 0
    assert chunks[-1].end_offset == len(text)
    assert all(first.end_offset >= second.start_offset for first, second in pairwise(chunks))

    suggestions = suggest_keywords(chunks)
    assert {suggestion.category for suggestion in suggestions} == {"personnel", "equipment"}
    assert all(suggestion.verification_status == "UNVERIFIED" for suggestion in suggestions)
    assert all(suggestion.evidence.page_number == 2 for suggestion in suggestions)

    matches = retrieve(chunks, "nhan su thiet bi")
    assert matches[0].chunk_id == chunks[-1].chunk_id
    assert matches[0].score == 4
    assert retrieve(chunks, "khongcotu") == []


def test_generated_dataset_matches_seeded_inputs() -> None:
    data = Path(__file__).resolve().parents[2] / "data"
    generator = runpy.run_path(str(data / "generate_synthetic.py"))
    fixture = data / "synthetic/generated-demo.json"
    checked_fixture = json.loads(fixture.read_text(encoding="utf-8"))
    generated = generator["generate"](generator["DEFAULT_SEED"])

    assert checked_fixture == generated
    assert len({company["id"] for company in generated["companies"]}) == 20
    assert len({tender["id"] for tender in generated["tenders"]}) == 8
    provenance = Provenance.model_validate(generated["provenance"])
    assert provenance.synthetic is True
    assert provenance.verification_status == "UNVERIFIED"
    changed = generator["generate"](generator["DEFAULT_SEED"] + 1)
    assert changed["companies"] != generated["companies"]
