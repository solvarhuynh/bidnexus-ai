import re
from secrets import token_urlsafe
from threading import Lock
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import JSON, Column, Engine, Integer, MetaData, String, Table, select
from sqlalchemy.exc import IntegrityError

COOKIE = "bidnexus_workspace"
PREFIX = "/api/v1/demo/workspace"
SESSION_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}\Z")
metadata = MetaData()
records = Table(
    "workspace_records",
    metadata,
    Column("workspace_id", String(43), primary_key=True),
    Column("kind", String(40), primary_key=True),
    Column("key", String(160), primary_key=True),
    Column("revision", Integer, nullable=False),
    Column("value", JSON, nullable=False),
)
Related = tuple[str, str, dict]


class WorkspaceDatabase:
    def __init__(self, engine: Engine):
        self.engine = engine
        self.ready = False
        self.lock = Lock()

    def ensure_schema(self) -> None:
        with self.lock:
            if not self.ready:
                metadata.create_all(self.engine)
                self.ready = True


class Workspace:
    def __init__(self, engine: Engine, workspace_id: str):
        self.engine = engine
        self.workspace_id = workspace_id

    def _where(self, kind: str, key: str | None = None):
        where = (records.c.workspace_id == self.workspace_id) & (records.c.kind == kind)
        return where if key is None else where & (records.c.key == key)

    def _insert(self, kind: str, key: str, value: dict):
        return records.insert().values(
            workspace_id=self.workspace_id,
            kind=kind,
            key=key,
            revision=value.get("revision", 1),
            value=value,
        )

    def list(self, kind: str) -> list[dict]:
        with self.engine.connect() as db:
            return list(db.scalars(select(records.c.value).where(self._where(kind))))

    def get(self, kind: str, key: str) -> dict | None:
        with self.engine.connect() as db:
            return db.scalar(select(records.c.value).where(self._where(kind, key)))

    def insert(self, kind: str, key: str, value: dict, *, related: Related | None = None) -> None:
        try:
            with self.engine.begin() as db:
                db.execute(self._insert(kind, key, value))
                if related is not None:
                    db.execute(self._insert(*related))
        except IntegrityError:
            raise HTTPException(409, "WORKSPACE_RECORD_CONFLICT") from None

    def replace(
        self,
        kind: str,
        key: str,
        expected_revision: int,
        value: dict,
        *,
        related: Related | None = None,
    ) -> None:
        if value.get("revision") != expected_revision + 1:
            raise ValueError("replacing a record requires its next revision")
        try:
            with self.engine.begin() as db:
                updated = db.execute(
                    records.update()
                    .where(
                        self._where(kind, key),
                        records.c.revision == expected_revision,
                    )
                    .values(revision=expected_revision + 1, value=value)
                )
                if updated.rowcount != 1:
                    raise HTTPException(409, "WORKSPACE_REVISION_CONFLICT")
                if related is not None:
                    db.execute(self._insert(*related))
        except IntegrityError:
            raise HTTPException(409, "WORKSPACE_RECORD_CONFLICT") from None


def workspace_database(request: Request) -> WorkspaceDatabase:
    database = getattr(request.app.state, "workspace_database", None)
    if database is None or request.url.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise HTTPException(404, "WORKSPACE_LOCAL_ONLY")
    database.ensure_schema()
    return database


def workspace(
    request: Request, database: Annotated[WorkspaceDatabase, Depends(workspace_database)]
):
    token = request.cookies.get(COOKIE, "")
    if not SESSION_TOKEN.fullmatch(token):
        raise HTTPException(401, "WORKSPACE_SESSION_REQUIRED")
    session = Workspace(database.engine, token)
    if session.get("session", "active") is None:
        raise HTTPException(401, "WORKSPACE_SESSION_REQUIRED")
    return session


def start_session(
    request: Request,
    response: Response,
    database: Annotated[WorkspaceDatabase, Depends(workspace_database)],
) -> dict[str, bool]:
    token = request.cookies.get(COOKIE, "")
    if SESSION_TOKEN.fullmatch(token) and Workspace(database.engine, token).get(
        "session", "active"
    ):
        return {"active": True}
    token = token_urlsafe(32)
    Workspace(database.engine, token).insert("session", "active", {"active": True})
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
        path=PREFIX,
        max_age=30 * 24 * 60 * 60,
    )
    return {"active": True}
