from io import BytesIO
from xml.etree.ElementTree import Element, SubElement, tostring
from zipfile import ZIP_DEFLATED, ZipFile

WORD = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
CONTENT_TYPES = "http://schemas.openxmlformats.org/package/2006/content-types"
RELATIONSHIPS = "http://schemas.openxmlformats.org/package/2006/relationships"
OFFICE_DOCUMENT = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"
)
SELECTION_LABELS = {
    "selected": "Phương án nằm trong danh mục đã tính",
    "excluded": "Gói bị loại theo thiết lập kịch bản",
    "eligibility_not_pass": "Chưa có phương án đạt điều kiện",
    "minimum_margin": "Doanh thu dưới giá sàn ở các phương án đạt điều kiện",
    "portfolio_tradeoff": "Không có trong danh mục được chọn với các ràng buộc hiện tại",
    "no_feasible_decision": "Bộ giải chưa trả về danh mục khả thi",
}


def _text(value: object) -> str:
    return "".join(
        char
        for char in str(value)
        if (
            char in "\t\n\r"
            or 0x20 <= ord(char) <= 0xD7FF
            or 0xE000 <= ord(char) <= 0xFFFD
            or ord(char) >= 0x10000
        )
    )


def _amount(value: int | None) -> str:
    return "—" if value is None else f"{value:,} VND"


def _add(body: Element, value: object, *, heading: bool = False) -> None:
    paragraph = SubElement(body, f"{{{WORD}}}p")
    run = SubElement(paragraph, f"{{{WORD}}}r")
    if heading:
        style = SubElement(run, f"{{{WORD}}}rPr")
        SubElement(style, f"{{{WORD}}}b")
        SubElement(style, f"{{{WORD}}}sz", {f"{{{WORD}}}val": "28"})
    SubElement(
        run,
        f"{{{WORD}}}t",
        {
            "{http://www.w3.org/XML/1998/namespace}space": "preserve",
        },
    ).text = _text(value)


def _details(body: Element, value: object, label: str = "") -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            _details(body, item, f"{label} / {key}" if label else key)
    elif isinstance(value, list):
        for index, item in enumerate(value, 1):
            _details(body, item, f"{label} {index}")
    elif value is not None:
        _add(body, f"{label}  {_amount(value) if label.endswith('_vnd') else value}")


def decision_docx(snapshot: dict) -> bytes:
    document = Element(f"{{{WORD}}}document")
    body = SubElement(document, f"{{{WORD}}}body")
    _add(body, "BidNexus AI · Phương án dự thầu", heading=True)
    _add(body, f"Kịch bản {snapshot['scenario_id']} · Phiên bản {snapshot['version']}")
    approval = snapshot["approval"]
    _add(body, f"Duyệt bởi {approval['actor']} · {approval['occurred_at']}")
    if approval["reason"]:
        _add(body, approval["reason"])
    result = snapshot["result"]
    _add(body, f"Trạng thái bộ giải {result['status']}")
    _add(body, f"Lợi nhuận nội bộ có điều kiện {_amount(result['profit_vnd'])}")
    for source in snapshot["requirements"]:
        _add(body, source["title"], heading=True)
        label = "SYNTHETIC" if source["synthetic"] else "Hồ sơ do người dùng cung cấp"
        _add(body, f"{label} · Gói {source['tender_id']} · Tài liệu {source['document_id']}")
        _add(body, f"Phiên bản hồ sơ {source['document_version']} · SHA-256 {source['file_hash']}")
        for item in source["requirements"]:
            _add(body, f"Trang {item['page_number']} · {item['evidence_text']}")
            threshold = f"{item['operator']} {item['threshold']} {item['unit']}"
            if item["threshold"] is None:
                threshold = "cần đối chiếu"
            _add(
                body,
                f"{item['verification_status']} · v{item['requirement_version']} · {threshold}",
            )
            if item.get("verified_by"):
                _add(body, f"Xác minh bởi {item['verified_by']} · {item['verified_at']}")
    if snapshot["what_if"]:
        _add(body, "Giả định what-if", heading=True)
        _details(body, snapshot["what_if"], "Điều khoản")
    selected = set(result["selected"])
    _add(body, "Ma trận điều kiện, dự toán và lịch triển khai", heading=True)
    for tender in result["tenders"]:
        _add(
            body,
            f"{tender.get('title', tender['tender_id'])} · {tender['eligibility']}",
            heading=True,
        )
        reason = tender.get("selection_reason")
        if reason:
            _add(body, f"Lý do · {SELECTION_LABELS.get(reason, reason)}")
        for alternative in tender["alternatives"]:
            marker = "Được chọn" if alternative["id"] in selected else "Không được chọn"
            _add(body, f"{marker} · {alternative['id']}")
            _details(body, {key: value for key, value in alternative.items() if key != "id"})
    _add(body, "Giả định vận hành và chi phí", heading=True)
    _details(body, snapshot["effective_input"])
    _add(body, "Nhật ký duyệt", heading=True)
    _details(body, snapshot["approval_history"], "Sự kiện")

    types = Element(f"{{{CONTENT_TYPES}}}Types")
    SubElement(
        types,
        f"{{{CONTENT_TYPES}}}Default",
        Extension="rels",
        ContentType="application/vnd.openxmlformats-package.relationships+xml",
    )
    SubElement(
        types,
        f"{{{CONTENT_TYPES}}}Override",
        PartName="/word/document.xml",
        ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml",
    )
    relationships = Element(f"{{{RELATIONSHIPS}}}Relationships")
    SubElement(
        relationships,
        f"{{{RELATIONSHIPS}}}Relationship",
        Id="rId1",
        Type=OFFICE_DOCUMENT,
        Target="word/document.xml",
    )
    content = BytesIO()
    with ZipFile(content, "w", ZIP_DEFLATED) as archive:
        for path, node in (
            ("[Content_Types].xml", types),
            ("_rels/.rels", relationships),
            ("word/document.xml", document),
        ):
            archive.writestr(path, tostring(node, encoding="utf-8", xml_declaration=True))
    return content.getvalue()
