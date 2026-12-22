from enum import StrEnum
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    PositiveInt,
    model_validator,
)

Nonempty = Annotated[str, Field(min_length=1)]
Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
BasisPoints = Annotated[int, Field(strict=True, ge=0, lt=10_000)]
Vnd = Annotated[int, Field(strict=True, ge=0)]
SignedVnd = Annotated[int, Field(strict=True)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Record(Contract):
    id: UUID
    tenant_id: UUID


class VerificationStatus(StrEnum):
    UNVERIFIED = "UNVERIFIED"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"


class EligibilityStatus(StrEnum):
    PASS = "PASS"
    FAIL = "FAIL"
    UNKNOWN = "UNKNOWN"


class Provenance(Contract):
    source_type: Literal["public_notice", "authorized_document", "manual", "synthetic"]
    source_url: str | None = None
    collected_at: AwareDatetime
    document_version: PositiveInt | None = None
    checksum: Sha256 | None = None
    usage_permission: Nonempty
    synthetic: bool
    verification_status: VerificationStatus
    seed: int | None = None

    @model_validator(mode="after")
    def check_source(self) -> Self:
        if self.synthetic != (self.source_type == "synthetic"):
            raise ValueError("synthetic must agree with source_type")
        if self.synthetic and self.seed is None:
            raise ValueError("synthetic sources require a seed")
        return self


class TimeWindow(Contract):
    start: AwareDatetime
    end: AwareDatetime

    @model_validator(mode="after")
    def check_order(self) -> Self:
        if self.end <= self.start:
            raise ValueError("end must follow start")
        return self


class Tender(Record):
    title: Nonempty
    notice_id: Nonempty | None = None
    deadline: AwareDatetime | None = None
    provenance: Provenance


class TenderDocument(Record):
    tender_id: UUID
    version: PositiveInt
    file_hash: Sha256
    provenance: Provenance

    @model_validator(mode="after")
    def check_provenance(self) -> Self:
        if (self.version, self.file_hash) != (
            self.provenance.document_version,
            self.provenance.checksum,
        ):
            raise ValueError("document provenance must match its version and hash")
        return self


class DocumentPage(Record):
    document_id: UUID
    page_number: PositiveInt
    text: str


class DocumentChunk(Record):
    page_id: UUID
    text: Nonempty
    start_offset: NonNegativeInt
    end_offset: PositiveInt

    @model_validator(mode="after")
    def check_offsets(self) -> Self:
        if self.end_offset <= self.start_offset:
            raise ValueError("end_offset must follow start_offset")
        return self


class Evidence(Record):
    document_id: UUID
    page_id: UUID
    chunk_id: UUID | None = None
    excerpt: Nonempty
    verification_status: VerificationStatus


class Requirement(Record):
    tender_id: UUID
    evidence_ids: list[UUID] = Field(min_length=1)
    label: Nonempty
    mandatory: bool
    scope: Literal["AGGREGATE", "PER_MEMBER", "PER_WORK_SHARE"] | None = None
    verification_status: VerificationStatus


class DecisionExplanation(Record):
    code: Nonempty
    summary: Nonempty
    evidence_ids: list[UUID] = Field(default_factory=list)
    requirement_ids: list[UUID] = Field(default_factory=list)


class EligibilityResult(Record):
    tender_id: UUID
    subject_type: Literal["company", "consortium"]
    subject_id: UUID
    status: EligibilityStatus
    rule_version: Nonempty
    explanation_ids: list[UUID] = Field(min_length=1)


class Company(Record):
    name: Nonempty
    provenance: Provenance


class CompanyCapability(Record):
    company_id: UUID
    kind: Nonempty
    description: Nonempty
    provenance: Provenance
    validity: TimeWindow | None = None


class ResourceAvailability(Record):
    company_id: UUID
    resource_key: Nonempty
    amount: NonNegativeInt
    unit: Literal["person", "person_hour", "equipment_unit"]
    window: TimeWindow
    provenance: Provenance


class ExistingContract(Record):
    company_id: UUID
    title: Nonempty
    window: TimeWindow
    provenance: Provenance


class Consent(Record):
    company_id: UUID
    recipient_tenant_id: UUID
    purpose: Nonempty
    shared_fields: list[Nonempty] = Field(min_length=1)
    window: TimeWindow
    granted_by: UUID
    revoked_at: AwareDatetime | None = None


class Consortium(Record):
    tender_id: UUID
    status: Literal["DRAFT", "PROPOSED", "COMMITTED"]


class ConsortiumMember(Record):
    consortium_id: UUID
    company_id: UUID
    consent_id: UUID | None = None
    work_share: Nonempty


class Scenario(Record):
    name: Nonempty


class ScenarioVersion(Record):
    scenario_id: UUID
    version: PositiveInt
    previous_version_id: UUID | None = None
    created_at: AwareDatetime
    created_by: UUID
    tender_ids: list[UUID] = Field(min_length=1)
    forced_tender_ids: list[UUID] = Field(default_factory=list)
    minimum_margin_bps: BasisPoints
    provenance: Provenance


class SimulationResult(Record):
    scenario_version_id: UUID
    model_version: Nonempty
    seed: int
    cost_vnd: Vnd
    shortage_person_hours: NonNegativeInt
    explanation_ids: list[UUID] = Field(default_factory=list)


class OptimizationResult(Record):
    scenario_version_id: UUID
    solver_version: Nonempty
    status: Literal["OPTIMAL", "FEASIBLE", "INFEASIBLE", "UNKNOWN", "MODEL_INVALID"]
    selected_tender_ids: list[UUID] = Field(default_factory=list)
    objective_vnd: SignedVnd | None = None
    explanation_ids: list[UUID] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_solution(self) -> Self:
        has_solution = self.status in {"OPTIMAL", "FEASIBLE"}
        if has_solution != (self.objective_vnd is not None):
            raise ValueError("objective_vnd is required only for a feasible solution")
        if not has_solution and self.selected_tender_ids:
            raise ValueError("selected_tender_ids requires a feasible solution")
        return self


class Approval(Record):
    scenario_version_id: UUID
    reviewer_id: UUID
    decision: Literal["APPROVED", "REJECTED"]
    decided_at: AwareDatetime
    reason: Nonempty | None = None


class AuditEvent(Record):
    actor_id: UUID
    occurred_at: AwareDatetime
    action: Nonempty
    resource_type: Nonempty
    resource_id: UUID
    previous_version_id: UUID | None = None
    new_version_id: UUID | None = None
