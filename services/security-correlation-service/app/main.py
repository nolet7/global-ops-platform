from prometheus_fastapi_instrumentator import Instrumentator
import os
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import FastAPI, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

app = FastAPI(title="security-correlation-service")



Instrumentator().instrument(app).expose(app, endpoint="/metrics")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "http://172.19.163.62:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

POSTGRES_USER = os.getenv("POSTGRES_USER", "globalops")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "globalops")
POSTGRES_DB = os.getenv("POSTGRES_DB", "globalops")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")

DATABASE_URL = (
    f"postgresql+psycopg2://{POSTGRES_USER}:{POSTGRES_PASSWORD}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

JWT_SECRET = os.getenv("JWT_SECRET", "super-secret-demo-key")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = 480

ALLOWED_REGIONS = ["us-east", "us-west", "eu-west", "ap-south"]
ALLOWED_SEVERITIES = ["low", "medium", "high", "critical"]
ALLOWED_SOURCES = ["siem", "edr", "email", "identity", "network", "printer", "device"]
ALLOWED_STATUSES = ["open", "investigating", "contained", "closed"]
ALLOWED_ROLES = ["viewer", "operator", "admin"]

DEMO_USERS = {
    "viewer": {"password": "viewer123", "role": "viewer"},
    "operator": {"password": "operator123", "role": "operator"},
    "admin": {"password": "admin123", "role": "admin"},
}

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class SecurityEventRecord(Base):
    __tablename__ = "security_correlation_events"

    event_id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False)
    source = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    region = Column(String, nullable=False)
    status = Column(String, nullable=False)
    asset_id = Column(String, nullable=False)
    correlation_key = Column(String, nullable=False)
    description = Column(Text, nullable=False)


class AuditLogRecord(Base):
    __tablename__ = "security_audit_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(String, nullable=False)
    actor = Column(String, nullable=False)
    role = Column(String, nullable=False)
    action = Column(String, nullable=False)
    service = Column(String, nullable=False)
    resource_type = Column(String, nullable=False)
    resource_id = Column(String, nullable=False)
    details = Column(Text, nullable=False)


class SecurityEventIn(BaseModel):
    event_id: str
    title: str
    source: Literal["siem", "edr", "email", "identity", "network", "printer", "device"]
    severity: Literal["low", "medium", "high", "critical"]
    region: Literal["us-east", "us-west", "eu-west", "ap-south"]
    status: Literal["open", "investigating", "contained", "closed"]
    asset_id: str
    correlation_key: str
    description: str


class SecurityEventUpdate(BaseModel):
    title: str | None = None
    source: Literal["siem", "edr", "email", "identity", "network", "printer", "device"] | None = None
    severity: Literal["low", "medium", "high", "critical"] | None = None
    region: Literal["us-east", "us-west", "eu-west", "ap-south"] | None = None
    status: Literal["open", "investigating", "contained", "closed"] | None = None
    asset_id: str | None = None
    correlation_key: str | None = None
    description: str | None = None


class LoginRequest(BaseModel):
    username: str
    password: str


Base.metadata.create_all(bind=engine)
from app.observability import setup_tracing
setup_tracing(app, engine)


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_access_token(username: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    payload = {"sub": username, "role": role, "exp": expire}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(authorization: str | None) -> tuple[str, str]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="missing bearer token")
    token = authorization.split(" ", 1)[1]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        username = payload.get("sub")
        role = payload.get("role")
        if not username or role not in ALLOWED_ROLES:
            raise HTTPException(status_code=401, detail="invalid token")
        return username, role
    except JWTError:
        raise HTTPException(status_code=401, detail="invalid token")


def require_auth(authorization: str | None = Header(default=None)) -> tuple[str, str]:
    return get_current_user(authorization)


def require_create_update(role: str):
    if role not in ["operator", "admin"]:
        raise HTTPException(status_code=403, detail="operator or admin role required")


def require_admin(role: str):
    if role != "admin":
        raise HTTPException(status_code=403, detail="admin role required")


def serialize_event(row: SecurityEventRecord):
    return {
        "event_id": row.event_id,
        "title": row.title,
        "source": row.source,
        "severity": row.severity,
        "region": row.region,
        "status": row.status,
        "asset_id": row.asset_id,
        "correlation_key": row.correlation_key,
        "description": row.description,
    }


def serialize_audit(row: AuditLogRecord):
    return {
        "id": row.id,
        "timestamp": row.timestamp,
        "actor": row.actor,
        "role": row.role,
        "action": row.action,
        "service": row.service,
        "resource_type": row.resource_type,
        "resource_id": row.resource_id,
        "details": row.details,
    }


def write_audit(db, actor: str, role: str, action: str, resource_type: str, resource_id: str, details: str):
    db.add(
        AuditLogRecord(
            timestamp=now_utc(),
            actor=actor,
            role=role,
            action=action,
            service="security-correlation-service",
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
        )
    )


@app.post("/auth/login")
def login(payload: LoginRequest):
    user = DEMO_USERS.get(payload.username)
    if not user or user["password"] != payload.password:
        raise HTTPException(status_code=401, detail="invalid credentials")
    token = create_access_token(payload.username, user["role"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "username": payload.username,
        "role": user["role"],
    }


@app.get("/health")
def health():
    return {"status": "ok", "service": "security-correlation-service"}


@app.get("/metadata")
def metadata():
    return {
        "regions": ALLOWED_REGIONS,
        "severities": ALLOWED_SEVERITIES,
        "sources": ALLOWED_SOURCES,
        "statuses": ALLOWED_STATUSES,
        "roles": ALLOWED_ROLES,
        "security_sort_fields": ["event_id", "title", "source", "severity", "region", "status", "asset_id", "correlation_key"],
        "audit_sort_fields": ["id", "timestamp", "actor", "action", "resource_id"],
    }


@app.get("/audit-logs")
def list_audit_logs(
    authorization: str | None = Header(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    sort_by: str = Query(default="id"),
    sort_order: str = Query(default="desc"),
):
    require_auth(authorization)
    db = SessionLocal()
    try:
        allowed = {
            "id": AuditLogRecord.id,
            "timestamp": AuditLogRecord.timestamp,
            "actor": AuditLogRecord.actor,
            "action": AuditLogRecord.action,
            "resource_id": AuditLogRecord.resource_id,
        }
        if sort_by not in allowed:
            raise HTTPException(status_code=400, detail="invalid sort_by")
        order_col = allowed[sort_by].desc() if sort_order == "desc" else allowed[sort_by].asc()
        total = db.query(AuditLogRecord).count()
        rows = db.query(AuditLogRecord).order_by(order_col).offset(offset).limit(limit).all()
        items = [serialize_audit(row) for row in rows]
        return {"items": items, "count": len(items), "total": total, "limit": limit, "offset": offset}
    finally:
        db.close()


@app.get("/events")
def list_events(
    authorization: str | None = Header(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    sort_by: str = Query(default="event_id"),
    sort_order: str = Query(default="asc"),
):
    require_auth(authorization)
    db = SessionLocal()
    try:
        allowed = {
            "event_id": SecurityEventRecord.event_id,
            "title": SecurityEventRecord.title,
            "source": SecurityEventRecord.source,
            "severity": SecurityEventRecord.severity,
            "region": SecurityEventRecord.region,
            "status": SecurityEventRecord.status,
            "asset_id": SecurityEventRecord.asset_id,
            "correlation_key": SecurityEventRecord.correlation_key,
        }
        if sort_by not in allowed:
            raise HTTPException(status_code=400, detail="invalid sort_by")
        order_col = allowed[sort_by].desc() if sort_order == "desc" else allowed[sort_by].asc()
        total = db.query(SecurityEventRecord).count()
        rows = db.query(SecurityEventRecord).order_by(order_col).offset(offset).limit(limit).all()
        items = [serialize_event(row) for row in rows]
        return {"items": items, "count": len(items), "total": total, "limit": limit, "offset": offset}
    finally:
        db.close()


@app.get("/events/{event_id}")
def get_event(event_id: str, authorization: str | None = Header(default=None)):
    require_auth(authorization)
    db = SessionLocal()
    try:
        row = db.query(SecurityEventRecord).filter(SecurityEventRecord.event_id == event_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="security event not found")
        return serialize_event(row)
    finally:
        db.close()


@app.post("/events")
def create_event(payload: SecurityEventIn, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_create_update(role)

    db = SessionLocal()
    try:
        existing = db.query(SecurityEventRecord).filter(SecurityEventRecord.event_id == payload.event_id).first()
        if existing:
            raise HTTPException(status_code=409, detail="security event already exists")

        row = SecurityEventRecord(
            event_id=payload.event_id,
            title=payload.title,
            source=payload.source,
            severity=payload.severity,
            region=payload.region,
            status=payload.status,
            asset_id=payload.asset_id,
            correlation_key=payload.correlation_key,
            description=payload.description,
        )
        db.add(row)
        write_audit(
            db,
            actor,
            role,
            "create",
            "security_event",
            payload.event_id,
            f"Created event with severity={payload.severity}, status={payload.status}, source={payload.source}",
        )
        db.commit()
        db.refresh(row)
        return {"message": "security event created", "event": serialize_event(row)}
    finally:
        db.close()


@app.put("/events/{event_id}")
def update_event(event_id: str, payload: SecurityEventUpdate, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_create_update(role)

    db = SessionLocal()
    try:
        row = db.query(SecurityEventRecord).filter(SecurityEventRecord.event_id == event_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="security event not found")

        changes = []

        if payload.title is not None:
            row.title = payload.title
            changes.append(f"title={payload.title}")
        if payload.source is not None:
            row.source = payload.source
            changes.append(f"source={payload.source}")
        if payload.severity is not None:
            row.severity = payload.severity
            changes.append(f"severity={payload.severity}")
        if payload.region is not None:
            row.region = payload.region
            changes.append(f"region={payload.region}")
        if payload.status is not None:
            row.status = payload.status
            changes.append(f"status={payload.status}")
        if payload.asset_id is not None:
            row.asset_id = payload.asset_id
            changes.append(f"asset_id={payload.asset_id}")
        if payload.correlation_key is not None:
            row.correlation_key = payload.correlation_key
            changes.append(f"correlation_key={payload.correlation_key}")
        if payload.description is not None:
            row.description = payload.description
            changes.append("description updated")

        write_audit(
            db,
            actor,
            role,
            "update",
            "security_event",
            event_id,
            ", ".join(changes) if changes else "No fields changed",
        )
        db.commit()
        db.refresh(row)
        return {"message": "security event updated", "event": serialize_event(row)}
    finally:
        db.close()


@app.delete("/events/{event_id}")
def delete_event(event_id: str, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_admin(role)

    db = SessionLocal()
    try:
        row = db.query(SecurityEventRecord).filter(SecurityEventRecord.event_id == event_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="security event not found")

        db.delete(row)
        write_audit(db, actor, role, "delete", "security_event", event_id, "Deleted security event")
        db.commit()
        return {"message": "security event deleted", "event_id": event_id}
    finally:
        db.close()


@app.get("/")
def root():
    return {"message": "security correlation service running"}
