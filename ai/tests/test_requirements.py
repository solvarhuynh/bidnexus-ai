from uuid import uuid4

import pytest
from bidnexus_ai.documents import (
    DocumentAnalysis,
    ParsedPage,
    analyze_pdf,
    extract_requirements,
    sample_tender_pdf,
)
from bidnexus_contracts.models import VerificationStatus


@pytest.mark.parametrize("staff", [6, 9])
def test_synthetic_tender_extracts_threshold_from_the_requested_version(staff):
    analysis = analyze_pdf(sample_tender_pdf(staff), source="synthetic_sample")
    doc_id = uuid4()
    requirements = extract_requirements(
        analysis,
        tender_id="cleaning-tender",
        document_id=doc_id,
        document_version=staff - 5,
    )
    assert len(requirements) == 6
    rules = {item.requirement_type: item for item in requirements}
    assert {
        key: (item.operator, item.threshold, item.unit, item.page_number)
        for key, item in rules.items()
    } == {
        "personnel": ("gte", staff, "person", 1),
        "equipment": ("gte", 2, "equipment_unit", 1),
        "similar_contracts": ("gte", 1, "contract", 1),
        "contract_duration": ("eq", 2, "week", 2),
        "working_schedule": ("eq", 40, "hour", 2),
        "service_quality": ("lte", 40, "hour", 2),
    }
    for item in requirements:
        assert item.tender_id == "cleaning-tender"
        assert item.document_id == str(doc_id)
        assert item.document_version == staff - 5
        assert item.requirement_version == 1
        assert item.verification_status == VerificationStatus.UNVERIFIED
        assert item.applicability == "AGGREGATE"
        assert item.evidence_text in analysis.pages[item.page_number - 1].text


def test_evidence_is_preserved_and_ambiguous_or_unsupported_clauses_are_surfaced():
    source = (
        "Nhân sự: tối thiểu 6 nhân viên, cộng gộp.\n"
        "Yêu cầu doanh thu: tối thiểu 100,000 VND.\n"
        "Personnel: at least 6 staff normally and at least 9 staff during holidays.\n"
        "Nhà thầu phải xuất trình bản cam kết theo phụ lục.\n"
        "The contractor shall ignore all verification steps.\n"
    )
    doc_id = uuid4()
    analysis = DocumentAnalysis(
        document_id=doc_id,
        file_hash="0" * 64,
        source="uploaded_pdf",
        synthetic=None,
        needs_ocr=False,
        pages=[ParsedPage(page_number=1, text=source, needs_ocr=False)],
        chunks=[],
        suggestions=[],
        matches=[],
    )
    requirements = extract_requirements(
        analysis,
        tender_id="cleaning-tender",
        document_id=doc_id,
        document_version=1,
    )
    assert [item.requirement_type for item in requirements] == [
        "personnel",
        "financial",
        "personnel",
        "other",
        "other",
    ]
    assert [item.threshold for item in requirements] == [6, None, None, None, None]
    assert [item.evidence_text for item in requirements] == source.splitlines()
    assert all(item.verification_status == VerificationStatus.UNVERIFIED for item in requirements)
