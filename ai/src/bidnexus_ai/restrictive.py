"""Heuristic flags for HSMT clauses that may restrict competition.

Luật Đấu thầu 22/2023/QH15 forbids tender conditions that limit participation or favour some
bidders (Điều 44 khoản 3; Điều 16 khoản 6 điểm k). Whether a clause actually breaks the law is a
legal judgement. These rules are explicit, adjustable heuristics: they only point a reviewer at a
clause and draft a polite clarification request. No rule here is a legal conclusion, and the
thresholds below are team assumptions, not values taken from a decree or circular.
"""

import re
from collections.abc import Sequence
from typing import Literal

from bidnexus_contracts.models import VerificationStatus
from bidnexus_contracts.requirements import VerifiedRequirement
from pydantic import BaseModel, Field, NonNegativeInt, PositiveInt

from bidnexus_ai.documents import normalize

Severity = Literal["low", "medium", "high"]

LEGAL_BASIS = (
    "Luật Đấu thầu số 22/2023/QH15, Điều 44 khoản 3 và Điều 16 khoản 6 điểm k "
    "(cần đối chiếu nguyên văn điều luật trước khi gửi)"
)

# Personnel / equipment asked vs. the team's own estimate of what the workload needs.
# 1.5x leaves room for shifts, leave and back-up staff; above 2x is hard to justify.
OVER_NEED_MEDIUM_RATIO = 1.5
OVER_NEED_HIGH_RATIO = 2.0
# Similar-contract value vs. package budget. A bidder is usually asked to have done a job of
# comparable size; asking for more than the package itself looks disproportionate.
SIMILAR_VALUE_MEDIUM_RATIO = 1.0
SIMILAR_VALUE_HIGH_RATIO = 1.5
# Revenue requirement vs. package value spread over a year (budget * 52 / duration_weeks).
REVENUE_MEDIUM_RATIO = 2.0
REVENUE_HIGH_RATIO = 3.0
# Count of similar contracts. One to two is common for facility services; more narrows the field.
SIMILAR_COUNT_MEDIUM = 3
SIMILAR_COUNT_HIGH = 5
# An SLA at or under this many minutes is "very short" for an on-site response.
SHORT_SLA_MINUTES = 30
# With a very short SLA, staffing above this ratio of the estimate is flagged together.
SLA_STAFF_RATIO = 1.2

class PackageContext(BaseModel):
    budget_vnd: NonNegativeInt = Field(strict=True)
    duration_weeks: PositiveInt
    estimated_headcount: PositiveInt | None = None
    estimated_equipment_units: PositiveInt | None = None

class RestrictiveFlag(BaseModel):
    rule_id: str
    severity: Severity
    requirement_id: str
    page_number: PositiveInt
    explanation: str
    legal_basis: str = LEGAL_BASIS
    evidence_text: str
    heuristic: Literal[True] = True

def _text(requirement: VerifiedRequirement) -> str:
    return " ".join(re.findall(r"[^\W_]+", normalize(requirement.evidence_text)))

def _has(text: str, phrases: Sequence[str]) -> bool:
    padded = f" {text} "
    return any(f" {phrase} " in padded for phrase in phrases)

def _flag(
    rule_id: str, severity: Severity, requirement: VerifiedRequirement, explanation: str
) -> RestrictiveFlag:
    return RestrictiveFlag(
        rule_id=rule_id,
        severity=severity,
        requirement_id=requirement.requirement_id,
        page_number=requirement.page_number,
        explanation=explanation,
        evidence_text=requirement.evidence_text,
    )

def _ratio_severity(ratio: float, medium: float, high: float) -> Severity | None:
    if ratio > high:
        return "high"
    if ratio > medium:
        return "medium"
    return None

def _times(ratio: float) -> str:
    return f"{ratio:.1f}".replace(".", ",")


def _grouped(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def _minutes(requirement: VerifiedRequirement) -> int | None:
    if requirement.threshold is None or requirement.operator not in ("lte", "eq"):
        return None
    unit = normalize(requirement.unit or "")
    if unit in {"minute", "minutes", "phut"}:
        return requirement.threshold
    if unit in {"hour", "hours", "gio"}:
        return requirement.threshold * 60
    return None

SITE_VISIT = (
    "khao sat hien truong", "tham quan hien truong", "khao sat thuc te", "hoi nghi tien dau thau",
    "site visit", "pre bid meeting", "prebid meeting",
)
ELIGIBILITY_WORDS = (
    "bat buoc", "phai", "loai", "khong dap ung", "khong hop le", "dieu kien", "must",
    "mandatory", "disqualified", "required",
)
BRAND_WORDS = (
    "nhan hieu", "thuong hieu", "xuat xu", "hang san xuat", "nha san xuat", "brand",
    "made in", "origin", "manufacturer",
)
EQUIVALENT_WORDS = ("hoac tuong duong", "or equivalent", "tuong duong")
SIMILAR_WORDS = ("hop dong tuong tu", "similar contract", "similar completed contract")
REVENUE_WORDS = ("doanh thu", "revenue")

def detect_restrictive_clauses(
    requirements: Sequence[VerifiedRequirement], context: PackageContext
) -> list[RestrictiveFlag]:
    """Return heuristic flags, most severe first. REJECTED or optional clauses are skipped."""
    active = [
        item
        for item in requirements
        if item.mandatory and item.verification_status != VerificationStatus.REJECTED
    ]
    flags: list[RestrictiveFlag] = []
    for item in active:
        text = _text(item)
        gte = item.operator in ("gte", "eq") and item.threshold is not None

        if item.requirement_type == "personnel" and gte and context.estimated_headcount:
            ratio = item.threshold / context.estimated_headcount
            severity = _ratio_severity(ratio, OVER_NEED_MEDIUM_RATIO, OVER_NEED_HIGH_RATIO)
            if severity:
                flags.append(_flag(
                    "R01_PERSONNEL_OVER_NEED", severity, item,
                    f"HSMT yêu cầu tối thiểu {item.threshold} nhân sự, gấp {_times(ratio)} lần mức "
                    f"ước tính {context.estimated_headcount} người cho khối lượng công việc.",
                ))

        if item.requirement_type == "equipment" and gte and context.estimated_equipment_units:
            ratio = item.threshold / context.estimated_equipment_units
            severity = _ratio_severity(ratio, OVER_NEED_MEDIUM_RATIO, OVER_NEED_HIGH_RATIO)
            if severity:
                flags.append(_flag(
                    "R02_EQUIPMENT_OVER_NEED", severity, item,
                    f"HSMT yêu cầu tối thiểu {item.threshold} thiết bị, gấp {_times(ratio)} lần "
                    f"mức ước tính {context.estimated_equipment_units} thiết bị.",
                ))

        is_vnd = normalize(item.unit or "") in {"vnd", "dong"}
        if gte and is_vnd and context.budget_vnd and (
            item.requirement_type == "similar_contracts" or _has(text, SIMILAR_WORDS)
        ):
            ratio = item.threshold / context.budget_vnd
            severity = _ratio_severity(ratio, SIMILAR_VALUE_MEDIUM_RATIO, SIMILAR_VALUE_HIGH_RATIO)
            if severity:
                flags.append(_flag(
                    "R03_SIMILAR_VALUE_DISPROPORTIONATE", severity, item,
                    f"Giá trị hợp đồng tương tự yêu cầu ({_grouped(item.threshold)} đồng) bằng "
                    f"{ratio:.0%} giá gói thầu ({_grouped(context.budget_vnd)} đồng).",
                ))
        elif gte and is_vnd and context.budget_vnd and _has(text, REVENUE_WORDS):
            annual = context.budget_vnd * 52 / context.duration_weeks
            ratio = item.threshold / annual
            severity = _ratio_severity(ratio, REVENUE_MEDIUM_RATIO, REVENUE_HIGH_RATIO)
            if severity:
                flags.append(_flag(
                    "R04_REVENUE_DISPROPORTIONATE", severity, item,
                    f"Doanh thu yêu cầu ({_grouped(item.threshold)} đồng) gấp {_times(ratio)} lần "
                    "giá trị gói thầu quy về một năm.",
                ))

        if item.requirement_type == "similar_contracts" and gte and not is_vnd:
            count = item.threshold
            severity = (
                "high" if count >= SIMILAR_COUNT_HIGH
                else "medium" if count >= SIMILAR_COUNT_MEDIUM else None
            )
            if severity:
                flags.append(_flag(
                    "R05_SIMILAR_COUNT_HIGH", severity, item,
                    f"HSMT yêu cầu tối thiểu {count} hợp đồng tương tự, cao hơn mức thường gặp "
                    "với dịch vụ vệ sinh và vận hành tòa nhà.",
                ))

        if _has(text, SITE_VISIT) and _has(text, ELIGIBILITY_WORDS):
            flags.append(_flag(
                "R06_SITE_VISIT_AS_ELIGIBILITY", "high", item,
                "Việc tham dự khảo sát hiện trường hoặc hội nghị tiền đấu thầu có vẻ được dùng "
                "làm điều kiện để hồ sơ dự thầu hợp lệ.",
            ))

        if _has(text, BRAND_WORDS):
            equivalent = _has(text, EQUIVALENT_WORDS)
            flags.append(_flag(
                "R07_BRAND_OR_ORIGIN", "low" if equivalent else "high", item,
                "HSMT nêu nhãn hiệu, hãng sản xuất hoặc xuất xứ cụ thể"
                + (" nhưng có cụm \"hoặc tương đương\"." if equivalent else
                   " mà không thấy cụm \"hoặc tương đương\"."),
            ))

    flags.extend(_sla_staffing(active, context))
    order = {"high": 0, "medium": 1, "low": 2}
    unique = {(flag.rule_id, flag.requirement_id): flag for flag in flags}
    return sorted(unique.values(), key=lambda flag: (order[flag.severity], flag.page_number))

def _sla_staffing(
    requirements: Sequence[VerifiedRequirement], context: PackageContext
) -> list[RestrictiveFlag]:
    if not context.estimated_headcount:
        return []
    staffing = [
        item for item in requirements
        if item.requirement_type == "personnel" and item.operator in ("gte", "eq")
        and item.threshold is not None
        and item.threshold > context.estimated_headcount * SLA_STAFF_RATIO
    ]
    if not staffing:
        return []
    most = max(staffing, key=lambda item: item.threshold or 0)
    flags = []
    for item in requirements:
        if item.requirement_type != "service_quality":
            continue
        minutes = _minutes(item)
        if minutes is not None and minutes <= SHORT_SLA_MINUTES:
            flags.append(_flag(
                "R08_SHORT_SLA_WITH_EXCESS_STAFF", "medium", item,
                f"SLA {minutes} phút đi cùng yêu cầu {most.threshold} nhân sự (trang "
                f"{most.page_number}), cao hơn ước tính {context.estimated_headcount} người; "
                "hai điều kiện cộng lại có thể chỉ phù hợp với nhà thầu đang thực hiện tại chỗ.",
            ))
    return flags

QUESTIONS = {
    "R01_PERSONNEL_OVER_NEED": "đề nghị Bên mời thầu làm rõ cơ sở xác định số lượng nhân sự "
    "tối thiểu so với khối lượng công việc nêu trong HSMT",
    "R02_EQUIPMENT_OVER_NEED": "đề nghị làm rõ cơ sở xác định số lượng thiết bị tối thiểu và "
    "khả năng chấp nhận thiết bị thuê hoặc cam kết huy động",
    "R03_SIMILAR_VALUE_DISPROPORTIONATE": "đề nghị làm rõ cơ sở xác định giá trị hợp đồng tương "
    "tự so với quy mô gói thầu",
    "R04_REVENUE_DISPROPORTIONATE": "đề nghị làm rõ cơ sở xác định mức doanh thu tối thiểu so với "
    "giá trị gói thầu",
    "R05_SIMILAR_COUNT_HIGH": "đề nghị làm rõ cơ sở yêu cầu số lượng hợp đồng tương tự và khả "
    "năng chấp nhận hợp đồng có quy mô tương đương",
    "R06_SITE_VISIT_AS_ELIGIBILITY": "đề nghị làm rõ việc không tham dự khảo sát hiện trường hoặc "
    "hội nghị tiền đấu thầu có phải là căn cứ loại hồ sơ dự thầu hay không",
    "R07_BRAND_OR_ORIGIN": "đề nghị làm rõ khả năng chấp nhận sản phẩm có thông số kỹ thuật "
    "tương đương của nhãn hiệu hoặc xuất xứ khác",
    "R08_SHORT_SLA_WITH_EXCESS_STAFF": "đề nghị làm rõ thời gian phản hồi yêu cầu và số lượng "
    "nhân sự tương ứng, cũng như khả năng bố trí nhân sự theo ca",
}

def draft_clarification_request(
    flags: Sequence[RestrictiveFlag],
    *,
    package_name: str,
    procuring_entity: str = "Bên mời thầu",
    bidder_name: str = "[Tên nhà thầu]",
    tender_code: str | None = None,
) -> str:
    """Template-only Vietnamese draft. The user decides whether and when to send it."""
    if not flags:
        raise ValueError("no flags to draft a clarification request from")
    code = f" (mã TBMT {tender_code})" if tender_code else ""
    lines = [
        "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM",
        "Độc lập - Tự do - Hạnh phúc",
        "",
        "ĐỀ NGHỊ LÀM RÕ HỒ SƠ MỜI THẦU",
        "",
        f"Kính gửi: {procuring_entity}",
        "",
        f"{bidder_name} đã nghiên cứu hồ sơ mời thầu gói thầu \"{package_name}\"{code} và trân "
        "trọng cảm ơn Bên mời thầu đã tạo điều kiện cho nhà thầu tham dự. Để chuẩn bị hồ sơ dự "
        "thầu đầy đủ và đúng yêu cầu, chúng tôi kính đề nghị Bên mời thầu xem xét, làm rõ các "
        "nội dung sau:",
        "",
    ]
    seen: set[tuple[str, str]] = set()
    index = 0
    for flag in flags:
        if (flag.rule_id, flag.requirement_id) in seen:
            continue
        seen.add((flag.rule_id, flag.requirement_id))
        index += 1
        excerpt = " ".join(flag.evidence_text.split())
        if len(excerpt) > 300:
            excerpt = excerpt[:297] + "..."
        question = QUESTIONS.get(flag.rule_id, "đề nghị làm rõ nội dung yêu cầu này")
        lines += [
            f"{index}. Trang {flag.page_number} của HSMT nêu: \"{excerpt}\".",
            f"   Nhà thầu {question}.",
            "",
        ]
    lines += [
        "Chúng tôi hiểu các yêu cầu trên có thể có lý do kỹ thuật riêng và mong nhận được giải "
        "thích của Bên mời thầu, nhằm bảo đảm tính cạnh tranh, công bằng và minh bạch theo quy "
        "định của Luật Đấu thầu số 22/2023/QH15.",
        "",
        "Trân trọng cảm ơn.",
        "",
        f"Đại diện {bidder_name}",
        "(Ký, ghi rõ họ tên, đóng dấu)",
    ]
    return "\n".join(lines)
