from base64 import b64decode, b64encode
from datetime import UTC, datetime
from time import perf_counter
from typing import Annotated, Literal
from uuid import UUID, uuid4

from bidnexus_ai.documents import (
    MAX_REQUIREMENTS,
    DocumentAnalysis,
    ParsedPage,
    extract_requirements,
    sample_tender_pdf,
)
from bidnexus_api.api.documents import UPLOAD_SLOTS, parse_document, read_upload
from bidnexus_api.workspace_store import Workspace, workspace
from bidnexus_contracts.models import Contract, Sha256, VerificationStatus
from bidnexus_contracts.requirements import (
    Applicability,
    RequirementActor,
    RequirementExcerpt,
    RequirementId,
    RequirementOperator,
    RequirementThreshold,
    RequirementType,
    RequirementUnit,
    RequirementVersion,
    VerifiedRequirement,
)
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import AwareDatetime, Field
from starlette.concurrency import run_in_threadpool

router = APIRouter(prefix="/api/v1/demo/workspace/tenders", tags=["workspace-tenders"])
Store = Annotated[Workspace, Depends(workspace)]
TenderTitle = Annotated[str, Query(min_length=1, max_length=160)]
MAX_DOCUMENT_VERSIONS = 8
MAX_REQUIREMENT_HISTORY = 1000


class DocumentVersion(Contract):
    document_id: str
    document_version: int
    file_hash: Sha256
    synthetic: bool
    needs_ocr: bool
    page_count: int
    uploaded_at: AwareDatetime
    processing_ms: float
    source: Literal["synthetic_template", "synthetic_upload", "uploaded_pdf"]


class TenderSummary(DocumentVersion):
    id: str
    title: str
    revision: int
    status: Literal["NEEDS_OCR", "NEEDS_VERIFICATION", "READY_FOR_EVALUATION"]
    created_at: AwareDatetime
    mandatory_count: int
    verified_count: int
    missing_count: int
    review_complete: bool
    reviewed_by: RequirementActor | None = None
    reviewed_at: AwareDatetime | None = None


class TenderReview(Contract):
    actor: RequirementActor
    reviewed_at: AwareDatetime
    document_version: int
    requirement_versions: dict[str, int]


class TenderRecord(TenderSummary):
    document_versions: list[DocumentVersion]
    requirements: list[VerifiedRequirement]
    requirement_history: list[VerifiedRequirement] = Field(default_factory=list)
    review_history: list[TenderReview] = Field(default_factory=list)


class TenderDetail(TenderRecord):
    pages: list[ParsedPage]


class RequirementReview(Contract):
    revision: RequirementVersion
    actor: RequirementActor
    requirement_type: RequirementType
    operator: RequirementOperator | None
    threshold: RequirementThreshold | None
    unit: RequirementUnit | None
    mandatory: bool
    applicability: Applicability | None
    work_share: RequirementId | None = None
    verification_status: Literal["VERIFIED", "REJECTED"] = "VERIFIED"


class ReviewConfirmation(Contract):
    revision: RequirementVersion
    actor: RequirementActor
    complete: Literal[True]


class ManualRequirement(Contract):
    revision: RequirementVersion
    page_number: RequirementVersion
    evidence_text: RequirementExcerpt


def tender_record(store: Workspace, tender_id: UUID) -> TenderRecord:
    record = store.get("tender", str(tender_id))
    if record is None:
        raise HTTPException(404, "TENDER_NOT_FOUND")
    return TenderRecord.model_validate(record)


def tender_pages(store: Workspace, record: TenderRecord) -> list[dict]:
    document = store.get("tender_document", record.document_id)
    if document is None:
        raise HTTPException(404, "DOCUMENT_NOT_FOUND")
    return document["pages"]


def detail(store: Workspace, record: TenderRecord) -> TenderDetail:
    return TenderDetail.model_validate(
        {**record.model_dump(), "pages": tender_pages(store, record)}
    )


def check_revision(record: TenderRecord, revision: int) -> None:
    if record.revision != revision:
        raise HTTPException(409, "TENDER_REVISION_CONFLICT")


def with_counts(record: TenderRecord, **changes) -> TenderRecord:
    candidate = record.model_copy(update=changes)
    mandatory = sum(requirement.mandatory for requirement in candidate.requirements)
    verified = sum(
        requirement.mandatory and requirement.verification_status == VerificationStatus.VERIFIED
        for requirement in candidate.requirements
    )
    return candidate.model_copy(
        update={
            "mandatory_count": mandatory,
            "verified_count": verified,
            "missing_count": mandatory - verified,
            "status": "NEEDS_OCR"
            if candidate.needs_ocr
            else ("READY_FOR_EVALUATION" if candidate.review_complete else "NEEDS_VERIFICATION"),
        }
    )


def amend_requirements(
    store: Workspace,
    record: TenderRecord,
    requirements: list[VerifiedRequirement],
    previous: VerifiedRequirement | None = None,
) -> TenderDetail:
    history = record.requirement_history
    if previous is not None:
        if len(history) >= MAX_REQUIREMENT_HISTORY:
            raise HTTPException(409, "REQUIREMENT_HISTORY_LIMIT")
        history = [*history, previous]
    updated = with_counts(
        record,
        requirements=requirements,
        requirement_history=history,
        review_complete=False,
        reviewed_by=None,
        reviewed_at=None,
        revision=record.revision + 1,
    )
    store.replace("tender", record.id, record.revision, updated.model_dump(mode="json"))
    return detail(store, updated)


def ingest(
    store: Workspace,
    content: bytes,
    analysis: DocumentAnalysis,
    title: str,
    source: Literal["synthetic_template", "synthetic_upload", "uploaded_pdf"],
    elapsed_ms: float,
    previous: TenderRecord | None = None,
) -> TenderDetail:
    synthetic = source != "uploaded_pdf"
    if previous and previous.file_hash == analysis.file_hash and previous.synthetic == synthetic:
        return detail(store, previous)
    now = datetime.now(UTC)
    document_id = uuid4()
    tender_id = previous.id if previous else str(uuid4())
    version = previous.document_version + 1 if previous else 1
    history = previous.requirement_history + previous.requirements if previous else []
    if version > MAX_DOCUMENT_VERSIONS:
        raise HTTPException(409, "DOCUMENT_VERSION_LIMIT")
    if len(history) > MAX_REQUIREMENT_HISTORY:
        raise HTTPException(409, "REQUIREMENT_HISTORY_LIMIT")
    new_document = DocumentVersion(
        document_id=str(document_id),
        document_version=version,
        file_hash=analysis.file_hash,
        synthetic=synthetic,
        needs_ocr=analysis.needs_ocr,
        page_count=len(analysis.pages),
        uploaded_at=now,
        processing_ms=elapsed_ms,
        source=source,
    )
    requirements = extract_requirements(
        analysis,
        tender_id=tender_id,
        document_id=document_id,
        document_version=version,
    )
    record = with_counts(
        TenderRecord(
            **new_document.model_dump(),
            id=tender_id,
            title=title,
            revision=previous.revision + 1 if previous else 1,
            status="NEEDS_VERIFICATION",
            created_at=previous.created_at if previous else now,
            mandatory_count=0,
            verified_count=0,
            missing_count=0,
            review_complete=False,
            document_versions=[*(previous.document_versions if previous else []), new_document],
            requirements=requirements,
            requirement_history=history,
            review_history=previous.review_history if previous else [],
        )
    )
    pages = [page.model_dump(mode="json") for page in analysis.pages]
    related = (
        "tender_document",
        str(document_id),
        {
            "revision": 1,
            "pages": pages,
            "pdf_base64": b64encode(content).decode("ascii"),
        },
    )
    value = record.model_dump(mode="json")
    if previous:
        store.replace("tender", tender_id, previous.revision, value, related=related)
    else:
        store.insert("tender", tender_id, value, related=related)
    return TenderDetail.model_validate({**value, "pages": pages})


async def uploaded_pdf(request: Request) -> tuple[bytes, DocumentAnalysis, float]:
    if not UPLOAD_SLOTS.acquire(blocking=False):
        raise HTTPException(503, "PARSER_BUSY")
    try:
        started = perf_counter()
        content, _ = await read_upload(request)
        analysis = await run_in_threadpool(parse_document, content, "", "uploaded_pdf")
    finally:
        UPLOAD_SLOTS.release()
    return content, analysis, round((perf_counter() - started) * 1000, 3)


@router.get("", response_model=list[TenderSummary])
def list_tenders(store: Store) -> list[TenderSummary]:
    records = sorted(store.list("tender"), key=lambda item: item["created_at"], reverse=True)
    return [
        TenderSummary.model_validate({field: item[field] for field in TenderSummary.model_fields})
        for item in records
    ]


@router.post("", status_code=201, response_model=TenderDetail)
async def create_tender(
    request: Request,
    store: Store,
    title: TenderTitle = "Hồ sơ mới",
    synthetic: bool = False,
) -> TenderDetail:
    if not title.strip():
        raise HTTPException(422, "TENDER_TITLE_REQUIRED")
    content, analysis, elapsed = await uploaded_pdf(request)
    source = "synthetic_upload" if synthetic else "uploaded_pdf"
    return await run_in_threadpool(ingest, store, content, analysis, title, source, elapsed)


@router.post("/sample", status_code=201, response_model=TenderDetail)
def create_sample_tender(
    store: Store,
    title: TenderTitle = "Hồ sơ vệ sinh (SYNTHETIC)",
    staff: Annotated[int, Query(ge=1, le=100_000)] = 6,
) -> TenderDetail:
    if not title.strip():
        raise HTTPException(422, "TENDER_TITLE_REQUIRED")
    started = perf_counter()
    content = sample_tender_pdf(staff)
    analysis = parse_document(content, "", "synthetic_sample")
    return ingest(
        store,
        content,
        analysis,
        title,
        "synthetic_template",
        round((perf_counter() - started) * 1000, 3),
    )


@router.get("/{tender_id}", response_model=TenderDetail)
def get_tender(store: Store, tender_id: UUID) -> TenderDetail:
    return detail(store, tender_record(store, tender_id))


@router.post("/{tender_id}/documents", response_model=TenderDetail)
async def add_document(
    request: Request,
    store: Store,
    tender_id: UUID,
    revision: Annotated[int, Query(ge=1)],
    synthetic: bool = False,
) -> TenderDetail:
    previous = await run_in_threadpool(tender_record, store, tender_id)
    check_revision(previous, revision)
    content, analysis, elapsed = await uploaded_pdf(request)
    source = "synthetic_upload" if synthetic else "uploaded_pdf"
    return await run_in_threadpool(
        ingest,
        store,
        content,
        analysis,
        previous.title,
        source,
        elapsed,
        previous,
    )


@router.get("/{tender_id}/documents/{version}/pdf", response_class=Response)
def source_pdf(store: Store, tender_id: UUID, version: int) -> Response:
    record = tender_record(store, tender_id)
    entry = next(
        (item for item in record.document_versions if item.document_version == version), None
    )
    document = store.get("tender_document", entry.document_id) if entry else None
    if document is None:
        raise HTTPException(404, "DOCUMENT_NOT_FOUND")
    return Response(
        b64decode(document["pdf_base64"]),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="bidnexus-{tender_id}-v{version}.pdf"',
            "Content-Security-Policy": "sandbox; default-src 'none'",
        },
    )


@router.post("/{tender_id}/requirements", status_code=201, response_model=TenderDetail)
def add_requirement(store: Store, tender_id: UUID, data: ManualRequirement) -> TenderDetail:
    record = tender_record(store, tender_id)
    check_revision(record, data.revision)
    if len(record.requirements) >= MAX_REQUIREMENTS:
        raise HTTPException(409, "REQUIREMENT_LIMIT")
    pages = tender_pages(store, record)
    page = next((item for item in pages if item["page_number"] == data.page_number), None)
    if page is None or data.evidence_text not in page["text"]:
        raise HTTPException(422, "EVIDENCE_NOT_ON_SOURCE_PAGE")
    if any(
        item.page_number == data.page_number and item.evidence_text == data.evidence_text
        for item in record.requirements
    ):
        raise HTTPException(409, "EVIDENCE_ALREADY_ATTACHED")
    requirement = VerifiedRequirement(
        requirement_id=str(uuid4()),
        tender_id=record.id,
        document_id=record.document_id,
        document_version=record.document_version,
        page_number=data.page_number,
        evidence_text=data.evidence_text,
        requirement_type="other",
    )
    return amend_requirements(store, record, [*record.requirements, requirement])


@router.post("/{tender_id}/requirements/{req_id}/verify", response_model=TenderDetail)
def verify_requirement(
    store: Store,
    tender_id: UUID,
    req_id: UUID,
    data: RequirementReview,
) -> TenderDetail:
    record = tender_record(store, tender_id)
    check_revision(record, data.revision)
    previous = next(
        (item for item in record.requirements if item.requirement_id == str(req_id)), None
    )
    if previous is None:
        raise HTTPException(404, "CURRENT_REQUIREMENT_NOT_FOUND")
    if (data.applicability == "PER_WORK_SHARE") != (data.work_share is not None):
        raise HTTPException(422, "WORK_SHARE_SCOPE_INVALID")
    if data.verification_status == "REJECTED" and data.mandatory:
        raise HTTPException(422, "REJECTED_CLAUSE_CANNOT_BE_MARKED_MANDATORY")
    fields = data.model_dump(exclude={"revision", "actor"})
    updated = VerifiedRequirement.model_validate(
        {
            **previous.model_dump(),
            **fields,
            "verified_by": data.actor,
            "verified_at": datetime.now(UTC),
            "requirement_version": previous.requirement_version + 1,
        }
    )
    return amend_requirements(
        store,
        record,
        [updated if item.requirement_id == str(req_id) else item for item in record.requirements],
        previous,
    )


@router.post("/{tender_id}/review", response_model=TenderDetail)
def complete_review(store: Store, tender_id: UUID, data: ReviewConfirmation) -> TenderDetail:
    record = tender_record(store, tender_id)
    check_revision(record, data.revision)
    if record.needs_ocr or not record.mandatory_count or record.missing_count:
        raise HTTPException(422, "MANDATORY_REVIEW_INCOMPLETE")
    if record.review_complete:
        return detail(store, record)
    now = datetime.now(UTC)
    review = TenderReview(
        actor=data.actor,
        reviewed_at=now,
        document_version=record.document_version,
        requirement_versions={
            requirement.requirement_id: requirement.requirement_version
            for requirement in record.requirements
        },
    )
    updated = with_counts(
        record,
        revision=record.revision + 1,
        review_complete=True,
        reviewed_by=data.actor,
        reviewed_at=now,
        review_history=[*record.review_history, review],
    )
    store.replace("tender", record.id, record.revision, updated.model_dump(mode="json"))
    return detail(store, updated)
