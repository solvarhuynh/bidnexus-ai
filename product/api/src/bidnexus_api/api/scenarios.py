from datetime import UTC, datetime
from time import perf_counter
from typing import Annotated, Literal
from uuid import UUID, uuid4

from bidnexus_api.decision_export import decision_docx
from bidnexus_api.workspace_store import PREFIX, Workspace, start_session, workspace
from bidnexus_contracts.models import Contract, VerificationStatus
from bidnexus_contracts.requirements import VerifiedRequirement
from bidnexus_decision.operations import DecisionInput, TenderRequirements, calculate_decision
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import Field, model_validator

router = APIRouter(prefix=PREFIX, tags=["workspace-decisions"])
router.add_api_route("/session", start_session, methods=["GET"])
Store = Annotated[Workspace, Depends(workspace)]
Actor = Annotated[str, Field(min_length=1, max_length=80)]
Version = Annotated[int, Field(ge=1, le=10_000)]
OPTION_FIELDS = ("status", "selected", "selected_tender_ids", "profit_vnd")
SUMMARY_FIELDS = ("scenario_id", "version", "status", "actor", "created_at", "parent_version")


class Assumption(Contract):
    tender_id: UUID
    requirement_id: Annotated[str, Field(min_length=1, max_length=100)]
    threshold: Annotated[int, Field(strict=True, ge=0, le=10**12)]


class Calculation(Contract):
    input: DecisionInput
    actor: Actor
    scenario_id: UUID | None = None
    parent_version: Version | None = None
    what_if: list[Assumption] = Field(default_factory=list, max_length=40)

    @model_validator(mode="after")
    def validate_version_and_assumptions(self):
        if (self.scenario_id is None) != (self.parent_version is None):
            raise ValueError("scenario_id and parent_version must be supplied together")
        if len({(item.tender_id, item.requirement_id) for item in self.what_if}) != len(
            self.what_if
        ):
            raise ValueError("what-if requirements must be unique")
        return self


class Undo(Contract):
    actor: Actor
    head_version: Version | None = None


class ApprovalAction(Contract):
    actor: Actor
    action: Literal["SUBMIT", "APPROVE", "REJECT"]
    reason: Annotated[str, Field(min_length=1, max_length=500)] | None = None


def _get(store: Workspace, kind: str, key: str) -> dict:
    value = store.get(kind, key)
    if value is None:
        raise HTTPException(404, "WORKSPACE_RECORD_NOT_FOUND")
    return value


def _snapshot(store: Workspace, scenario_id: UUID, version: int) -> dict:
    return _get(store, "scenario_version", f"{scenario_id}:{version}")


def _summary(snapshot: dict) -> dict:
    return {field: snapshot[field] for field in SUMMARY_FIELDS}


def _requirements(
    store: Workspace,
    calculation: Calculation,
) -> tuple[list[dict], list[TenderRequirements]]:
    snapshots = []
    engine_tenders = []
    assumptions = {(str(item.tender_id), item.requirement_id): item for item in calculation.what_if}
    for plan in calculation.input.tenders:
        tender_id = str(plan.tender_id)
        record = _get(store, "tender", tender_id)
        originals = [VerifiedRequirement.model_validate(value) for value in record["requirements"]]
        effective = []
        for requirement in originals:
            change = assumptions.pop((tender_id, str(requirement.requirement_id)), None)
            if change is not None:
                if (
                    requirement.verification_status != VerificationStatus.VERIFIED
                    or requirement.threshold is None
                    or requirement.operator is None
                ):
                    raise HTTPException(422, "WHAT_IF_REQUIRES_VERIFIED_THRESHOLD")
                requirement = requirement.model_copy(update={"threshold": change.threshold})
            effective.append(requirement)
        snapshots.append(
            {
                "tender_id": tender_id,
                **{
                    field: record[field]
                    for field in (
                        "title",
                        "document_id",
                        "document_version",
                        "file_hash",
                        "synthetic",
                        "needs_ocr",
                        "review_complete",
                        "revision",
                        "source",
                        "uploaded_at",
                        "reviewed_by",
                        "reviewed_at",
                    )
                },
                "requirements": [item.model_dump(mode="json") for item in originals],
            }
        )
        engine_tenders.append(
            TenderRequirements(
                tender_id=tender_id,
                title=record["title"],
                requirements=effective,
                review_complete=record["review_complete"],
                needs_ocr=record["needs_ocr"],
            )
        )
    if assumptions:
        raise HTTPException(422, "WHAT_IF_REQUIREMENT_NOT_IN_CURRENT_DOCUMENT")
    return snapshots, engine_tenders


def _comparison(baseline: dict, current: dict) -> dict:
    def summarize(result: dict) -> dict:
        return {field: result.get(field) for field in OPTION_FIELDS}

    def per_tender(result: dict) -> dict:
        return {item["tender_id"]: item for item in result["tenders"]}

    before = per_tender(baseline["result"])
    after = per_tender(current["result"])
    changed_inputs = [
        field for field, value in current["input"].items() if baseline["input"].get(field) != value
    ]
    changed_inputs += [
        field for field in ("requirements", "what_if") if baseline[field] != current[field]
    ]
    return {
        "baseline_version": baseline["version"],
        "current_version": current["version"],
        "changed_inputs": changed_inputs,
        "baseline": summarize(baseline["result"]),
        "current": summarize(current["result"]),
        "changes": [
            {"tender_id": key, "before": before.get(key), "after": after.get(key)}
            for key in sorted(before.keys() | after.keys())
            if before.get(key) != after.get(key)
        ],
    }


def _record(store: Workspace, head: dict, snapshot: dict) -> None:
    scenario_id = snapshot["scenario_id"]
    version = snapshot["version"]
    related = ("scenario_version", f"{scenario_id}:{version}", snapshot)
    value = {"scenario_id": scenario_id, "version": version, "revision": version}
    if version == 1:
        store.insert("scenario_head", scenario_id, value, related=related)
    else:
        store.replace("scenario_head", scenario_id, head["revision"], value, related=related)


@router.get("/scenarios")
def list_scenarios(store: Store) -> list[dict]:
    return sorted(
        [
            _summary(_snapshot(store, UUID(head["scenario_id"]), head["version"]))
            for head in store.list("scenario_head")
        ],
        key=lambda item: item["created_at"],
        reverse=True,
    )


@router.get("/scenarios/{scenario_id}")
def list_versions(store: Store, scenario_id: UUID) -> list[dict]:
    head = _get(store, "scenario_head", str(scenario_id))["version"]
    return [_summary(_snapshot(store, scenario_id, version)) for version in range(head, 0, -1)]


@router.get("/scenarios/{scenario_id}/{version}")
def get_version(store: Store, scenario_id: UUID, version: Version) -> dict:
    return _snapshot(store, scenario_id, version)


@router.post("/scenarios", status_code=201)
def calculate(store: Store, request: Calculation) -> dict:
    started = perf_counter()
    scenario_id = request.scenario_id or uuid4()
    head = _get(store, "scenario_head", str(scenario_id)) if request.scenario_id else {"version": 0}
    if request.scenario_id and head["version"] != request.parent_version:
        raise HTTPException(409, "SCENARIO_VERSION_CONFLICT")
    if head["version"] >= 100:
        raise HTTPException(409, "SCENARIO_VERSION_LIMIT")
    at = datetime.now(UTC)
    sources, tender_inputs = _requirements(store, request)
    inputs = request.input
    baseline = _snapshot(store, scenario_id, 1) if request.parent_version else None
    if inputs.locked_ids:
        reference = (
            baseline["result"]
            if baseline
            else calculate_decision(
                inputs.model_copy(update={"locked_ids": []}),
                tender_inputs,
                evaluated_at=at,
            ).model_dump(mode="json")
        )
        if reference.get("status") not in {"OPTIMAL", "FEASIBLE"}:
            raise HTTPException(422, "SCENARIO_LOCK_REQUIRES_FEASIBLE_BASELINE")
        selected = set(reference["selected_tender_ids"])
        locked = set(inputs.locked_ids)
        inputs = inputs.model_copy(
            update={
                "locked_ids": [],
                "forced_ids": sorted(set(inputs.forced_ids) | (locked & selected)),
                "excluded_ids": sorted(set(inputs.excluded_ids) | (locked - selected)),
            }
        )
    result = calculate_decision(inputs, tender_inputs, evaluated_at=at)
    version = head["version"] + 1
    snapshot = {
        "scenario_id": str(scenario_id),
        "version": version,
        "revision": 1,
        "parent_version": request.parent_version,
        "actor": request.actor,
        "created_at": at.isoformat(),
        "status": "CALCULATED" if version == 1 else "DRAFT",
        "approval": None,
        "approval_history": [],
        "input": request.input.model_dump(mode="json"),
        "effective_input": inputs.model_dump(mode="json"),
        "requirements": sources,
        "what_if": [item.model_dump(mode="json") for item in request.what_if],
        "provenance": {
            "capacity_and_costs": "manual_assumptions",
            "clauses": "verified_document_versions",
        },
        "result": result.model_dump(mode="json"),
        "processing_ms": round((perf_counter() - started) * 1000, 3),
    }
    snapshot["comparison"] = _comparison(baseline or snapshot, snapshot)
    _record(store, head, snapshot)
    return snapshot


@router.post("/scenarios/{scenario_id}/{version}/undo", status_code=201)
def undo(store: Store, scenario_id: UUID, version: Version, request: Undo) -> dict:
    head = _get(store, "scenario_head", str(scenario_id))
    if request.head_version is not None and request.head_version != head["version"]:
        raise HTTPException(409, "SCENARIO_VERSION_CONFLICT")
    if head["version"] >= 100:
        raise HTTPException(409, "SCENARIO_VERSION_LIMIT")
    original = _snapshot(store, scenario_id, version)
    if version >= head["version"]:
        raise HTTPException(409, "UNDO_REQUIRES_OLDER_VERSION")
    snapshot = {
        **original,
        "actor": request.actor,
        "version": head["version"] + 1,
        "revision": 1,
        "created_at": datetime.now(UTC).isoformat(),
        "parent_version": head["version"],
        "restored_from_version": version,
        "status": "DRAFT",
        "approval": None,
        "approval_history": [],
    }
    snapshot["comparison"] = _comparison(_snapshot(store, scenario_id, 1), snapshot)
    _record(store, head, snapshot)
    return snapshot


@router.post("/scenarios/{scenario_id}/{version}/approval")
def approval(store: Store, scenario_id: UUID, version: Version, request: ApprovalAction) -> dict:
    snapshot = _snapshot(store, scenario_id, version)
    states, target = {
        "SUBMIT": ({"CALCULATED", "DRAFT"}, "PENDING_APPROVAL"),
        "APPROVE": ({"PENDING_APPROVAL"}, "APPROVED"),
        "REJECT": ({"PENDING_APPROVAL"}, "REJECTED"),
    }[request.action]
    if snapshot["status"] not in states:
        raise HTTPException(409, "INVALID_APPROVAL_TRANSITION")
    if snapshot["result"]["status"] not in {"OPTIMAL", "FEASIBLE"}:
        raise HTTPException(422, "APPROVAL_REQUIRES_FEASIBLE_RESULT")
    event = {
        "status": target,
        "actor": request.actor,
        "reason": request.reason,
        "occurred_at": datetime.now(UTC).isoformat(),
    }
    updated = {
        **snapshot,
        "revision": snapshot["revision"] + 1,
        "status": target,
        "approval": event,
        "approval_history": [*snapshot["approval_history"], event],
    }
    store.replace("scenario_version", f"{scenario_id}:{version}", snapshot["revision"], updated)
    return updated


@router.get("/scenarios/{scenario_id}/{version}/export")
def export(store: Store, scenario_id: UUID, version: Version) -> Response:
    snapshot = _snapshot(store, scenario_id, version)
    if snapshot["status"] != "APPROVED":
        raise HTTPException(409, "EXPORT_REQUIRES_APPROVAL")
    return Response(
        decision_docx(snapshot),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f'attachment; filename="bidnexus-{scenario_id}-v{version}.docx"'
        },
    )
