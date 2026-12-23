from datetime import UTC, datetime

import pytest
from bidnexus_ai.restrictive import (
    LEGAL_BASIS,
    PackageContext,
    detect_restrictive_clauses,
    draft_clarification_request,
)
from bidnexus_contracts.models import VerificationStatus
from bidnexus_contracts.requirements import VerifiedRequirement


def req(rid: str, kind: str, text: str, page: int = 1, **fields) -> VerifiedRequirement:
    return VerifiedRequirement(
        requirement_id=rid, tender_id="T1", document_id="D1", document_version=1,
        page_number=page, evidence_text=text, requirement_type=kind, **fields,
    )

CONTEXT = PackageContext(
    budget_vnd=2_000_000_000, duration_weeks=52, estimated_headcount=10,
    estimated_equipment_units=4,
)

def rules(flags):
    return {(flag.rule_id, flag.requirement_id): flag.severity for flag in flags}

def test_each_rule_fires_on_its_case_with_page_and_legal_basis() -> None:
    requirements = [
        req("p", "personnel", "Nhân sự: tối thiểu 25 nhân viên.", 3,
            operator="gte", threshold=25, unit="person"),
        req("e", "equipment", "Thiết bị: tối thiểu 7 máy chà sàn.", 4,
            operator="gte", threshold=7, unit="equipment_unit"),
        req("v", "similar_contracts",
            "Có 01 hợp đồng tương tự giá trị tối thiểu 3.500.000.000 đồng.", 5,
            operator="gte", threshold=3_500_000_000, unit="vnd"),
        req("r", "financial", "Doanh thu bình quân tối thiểu 5.000.000.000 đồng/năm.", 5,
            operator="gte", threshold=5_000_000_000, unit="VND"),
        req("c", "similar_contracts", "Tối thiểu 5 hợp đồng tương tự trong 3 năm.", 6,
            operator="gte", threshold=5, unit="contract"),
        req("s", "other",
            "Nhà thầu bắt buộc tham dự khảo sát hiện trường, nếu không sẽ bị loại.", 7),
        req("b", "equipment", "Hóa chất phải của nhãn hiệu Diversey, xuất xứ châu Âu.", 8),
        req("b2", "equipment", "Máy hút bụi nhãn hiệu Karcher hoặc tương đương.", 8),
        req("sla", "service_quality", "Có mặt không quá 15 phút khi có sự cố.", 9,
            operator="lte", threshold=15, unit="phút"),
    ]
    flags = detect_restrictive_clauses(requirements, CONTEXT)

    assert rules(flags) == {
        ("R01_PERSONNEL_OVER_NEED", "p"): "high",          # 25 / 10 = 2.5x
        ("R02_EQUIPMENT_OVER_NEED", "e"): "medium",        # 7 / 4 = 1.75x
        ("R03_SIMILAR_VALUE_DISPROPORTIONATE", "v"): "high",  # 175% of budget
        ("R04_REVENUE_DISPROPORTIONATE", "r"): "medium",   # 2.5x annual value
        ("R05_SIMILAR_COUNT_HIGH", "c"): "high",
        ("R06_SITE_VISIT_AS_ELIGIBILITY", "s"): "high",
        ("R07_BRAND_OR_ORIGIN", "b"): "high",
        ("R07_BRAND_OR_ORIGIN", "b2"): "low",
        ("R08_SHORT_SLA_WITH_EXCESS_STAFF", "sla"): "medium",
    }
    severities = [flag.severity for flag in flags]
    assert severities == sorted(severities, key=["high", "medium", "low"].index)
    pages = {flag.requirement_id: flag.page_number for flag in flags}
    assert pages["s"] == 7 and pages["sla"] == 9
    assert all(flag.legal_basis == LEGAL_BASIS and flag.heuristic for flag in flags)
    assert "Điều 44 khoản 3" in LEGAL_BASIS
    assert "2,5 lần" in next(flag for flag in flags if flag.requirement_id == "p").explanation

def test_proportionate_clauses_and_missing_estimates_raise_no_flag() -> None:
    requirements = [
        req("p", "personnel", "Nhân sự: tối thiểu 12 nhân viên.", operator="gte",
            threshold=12, unit="person"),
        req("v", "similar_contracts", "01 hợp đồng tương tự tối thiểu 1.400.000.000 đồng.",
            operator="gte", threshold=1_400_000_000, unit="vnd"),
        req("c", "similar_contracts", "Tối thiểu 1 hợp đồng tương tự.", operator="gte",
            threshold=1, unit="contract"),
        req("sla", "service_quality", "Có mặt không quá 30 phút.", operator="lte",
            threshold=30, unit="minute"),
        req("x", "other", "Khuyến khích nhà thầu khảo sát hiện trường trước khi lập hồ sơ."),
    ]
    assert detect_restrictive_clauses(requirements, CONTEXT) == []

    unknown = PackageContext(budget_vnd=2_000_000_000, duration_weeks=52)
    staffing = [req("p", "personnel", "tối thiểu 90 nhân viên", operator="gte", threshold=90)]
    assert detect_restrictive_clauses(staffing, unknown) == []

def test_rejected_and_optional_clauses_are_skipped() -> None:
    reviewed = req(
        "s", "other", "Bắt buộc tham dự hội nghị tiền đấu thầu.",
        verification_status=VerificationStatus.REJECTED, verified_by="reviewer",
        verified_at=datetime(2026, 12, 23, tzinfo=UTC),
    )
    optional = req("b", "other", "Ưu tiên thương hiệu Karcher.", mandatory=False)
    assert detect_restrictive_clauses([reviewed, optional], CONTEXT) == []

def test_clarification_draft_is_polite_and_cites_each_page() -> None:
    requirements = [
        req("p", "personnel", "Nhân sự: tối thiểu 25 nhân viên.", 3,
            operator="gte", threshold=25, unit="person"),
        req("s", "other", "Bắt buộc tham dự khảo sát hiện trường.", 7),
    ]
    flags = detect_restrictive_clauses(requirements, CONTEXT)
    draft = draft_clarification_request(
        flags, package_name="Dịch vụ vệ sinh năm 2027", procuring_entity="Bệnh viện A",
        bidder_name="Công ty B", tender_code="IB2700000000-00",
    )

    assert "ĐỀ NGHỊ LÀM RÕ HỒ SƠ MỜI THẦU" in draft
    assert "Kính gửi: Bệnh viện A" in draft
    assert "IB2700000000-00" in draft
    assert "1. Trang 3" in draft and "2. Trang 7" in draft
    assert "khảo sát hiện trường" in draft
    assert "Trân trọng cảm ơn." in draft
    assert "vi phạm" not in draft
    with pytest.raises(ValueError):
        draft_clarification_request([], package_name="x")
