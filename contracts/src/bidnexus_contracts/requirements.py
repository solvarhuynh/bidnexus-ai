from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, Field, model_validator

from bidnexus_contracts.models import Contract, VerificationStatus

RequirementType = Literal[
    "personnel",
    "equipment",
    "similar_contracts",
    "certification",
    "working_schedule",
    "contract_duration",
    "service_quality",
    "financial",
    "other",
]
RequirementOperator = Literal["gte", "eq", "lte"]
Applicability = Literal["AGGREGATE", "PER_MEMBER", "PER_WORK_SHARE"]
RequirementId = Annotated[str, Field(min_length=1, max_length=80)]
RequirementThreshold = Annotated[int, Field(strict=True, ge=0, le=10**12)]
RequirementUnit = Annotated[str, Field(min_length=1, max_length=50)]
RequirementActor = Annotated[str, Field(min_length=1, max_length=100)]
RequirementExcerpt = Annotated[str, Field(min_length=1, max_length=2000)]
RequirementVersion = Annotated[int, Field(strict=True, ge=1)]


class VerifiedRequirement(Contract):
    """A source-bound requirement revision, including its unverified initial state."""

    requirement_id: RequirementId
    tender_id: RequirementId
    document_id: RequirementId
    document_version: RequirementVersion
    page_number: RequirementVersion
    evidence_text: RequirementExcerpt
    requirement_type: RequirementType
    operator: RequirementOperator | None = None
    threshold: RequirementThreshold | None = None
    unit: RequirementUnit | None = None
    mandatory: bool = True
    applicability: Applicability | None = None
    work_share: RequirementId | None = None
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    verified_by: RequirementActor | None = None
    verified_at: AwareDatetime | None = None
    requirement_version: RequirementVersion = 1

    @model_validator(mode="after")
    def validate_revision(self) -> Self:
        if (self.applicability == "PER_WORK_SHARE") != (self.work_share is not None):
            raise ValueError("work-share scope requires the work-share label")
        if self.verification_status == VerificationStatus.UNVERIFIED:
            if self.verified_by is not None or self.verified_at is not None:
                raise ValueError("unverified revisions have no reviewer")
        elif self.verified_by is None or self.verified_at is None:
            raise ValueError("review decisions require an actor label and timestamp")
        return self
