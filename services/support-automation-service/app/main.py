import os
import time
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from datetime import datetime, timedelta, timezone
from typing import Literal

import httpx
from fastapi import FastAPI
from fastapi import HTTPException, Header, Query
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from jose import jwt, JWTError
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.models import SupportCase
from app.observability import setup_tracing
from app.otel_business_metrics import timed_transaction

app = FastAPI(title="support-automation-service")

# ===== SRE Metrics =====
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["service", "method", "path", "status"]
)

HTTP_REQUEST_ERRORS_TOTAL = Counter(
    "http_request_errors_total",
    "Total HTTP error requests",
    ["service", "method", "path", "status"]
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["service", "method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10)
)

HTTP_REQUESTS_IN_FLIGHT = Gauge(
    "http_requests_in_flight",
    "In-flight HTTP requests",
    ["service"]
)

SERVICE_NAME_METRICS = "support-automation-service"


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

DEVICE_SERVICE_URL = os.getenv("DEVICE_SERVICE_URL", "http://device-registry-service:8000")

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
ALLOWED_CASE_STATUSES = ["open", "in_progress", "closed"]
ALLOWED_SEVERITIES = ["low", "medium", "high", "critical"]
ALLOWED_ROLES = ["viewer", "operator", "admin"]

DEMO_USERS = {
    "viewer": {"password": "viewer123", "role": "viewer"},
    "operator": {"password": "operator123", "role": "operator"},
    "admin": {"password": "admin123", "role": "admin"},
}

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class SupportCaseRecord(Base):
    __tablename__ = "support_cases"

    case_id = Column(String, primary_key=True, index=True)
    device_id = Column(String, nullable=False)
    region = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    status = Column(String, nullable=False)
    summary = Column(String, nullable=False)


class SupportAuditLogRecord(Base):
    __tablename__ = "support_audit_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(String, nullable=False)
    actor = Column(String, nullable=False)
    role = Column(String, nullable=False)
    action = Column(String, nullable=False)
    service = Column(String, nullable=False)
    resource_type = Column(String, nullable=False)
    resource_id = Column(String, nullable=False)
    details = Column(Text, nullable=False)


class SupportCaseUpdate(BaseModel):
    status: Literal["open", "in_progress", "closed"] | None = None
    severity: Literal["low", "medium", "high", "critical"] | None = None
    summary: str | None = None
    region: Literal["us-east", "us-west", "eu-west", "ap-south"] | None = None


class LoginRequest(BaseModel):
    username: str
    password: str


Base.metadata.create_all(bind=engine)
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


def serialize_case(row: SupportCaseRecord):
    return {
        "case_id": row.case_id,
        "device_id": row.device_id,
        "region": row.region,
        "severity": row.severity,
        "status": row.status,
        "summary": row.summary,
    }


def serialize_audit(row: SupportAuditLogRecord):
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
        SupportAuditLogRecord(
            timestamp=now_utc(),
            actor=actor,
            role=role,
            action=action,
            service="support-automation-service",
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
        )
    )




@app.middleware("http")
async def prometheus_http_metrics(request, call_next):
    path = request.url.path

    # Skip metrics endpoint itself to avoid noisy self-scraping recursion
    if path == "/metrics":
        return await call_next(request)

    HTTP_REQUESTS_IN_FLIGHT.labels(service=SERVICE_NAME_METRICS).inc()
    start = time.perf_counter()

    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    except Exception:
        HTTP_REQUEST_ERRORS_TOTAL.labels(
            service=SERVICE_NAME_METRICS,
            method=request.method,
            path=path,
            status="500"
        ).inc()
        raise
    finally:
        duration = time.perf_counter() - start
        HTTP_REQUEST_DURATION_SECONDS.labels(
            service=SERVICE_NAME_METRICS,
            method=request.method,
            path=path
        ).observe(duration)

        HTTP_REQUESTS_TOTAL.labels(
            service=SERVICE_NAME_METRICS,
            method=request.method,
            path=path,
            status=str(status_code)
        ).inc()

        if status_code >= 400:
            HTTP_REQUEST_ERRORS_TOTAL.labels(
                service=SERVICE_NAME_METRICS,
                method=request.method,
                path=path,
                status=str(status_code)
            ).inc()

        HTTP_REQUESTS_IN_FLIGHT.labels(service=SERVICE_NAME_METRICS).dec()




@app.get("/slow")
async def slow_endpoint(seconds: int = 5):
    finish_metric = timed_transaction(
        status="success",
        user_tier="premium",
        amount=249.99
    )
    try:
        import asyncio
        await asyncio.sleep(seconds)
        return {"status": "ok", "slept_seconds": seconds}
    finally:
        finish_metric()

@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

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
    return {"status": "ok", "service": "support-automation-service"}


@app.get("/metadata")
def case_metadata():
    return {
        "regions": ALLOWED_REGIONS,
        "statuses": ALLOWED_CASE_STATUSES,
        "severities": ALLOWED_SEVERITIES,
        "roles": ALLOWED_ROLES,
        "case_sort_fields": ["case_id", "device_id", "region", "severity", "status"],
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
            "id": SupportAuditLogRecord.id,
            "timestamp": SupportAuditLogRecord.timestamp,
            "actor": SupportAuditLogRecord.actor,
            "action": SupportAuditLogRecord.action,
            "resource_id": SupportAuditLogRecord.resource_id,
        }
        if sort_by not in allowed:
            raise HTTPException(status_code=400, detail="invalid sort_by")
        order_col = allowed[sort_by].desc() if sort_order == "desc" else allowed[sort_by].asc()

        total = db.query(SupportAuditLogRecord).count()
        rows = db.query(SupportAuditLogRecord).order_by(order_col).offset(offset).limit(limit).all()
        items = [serialize_audit(row) for row in rows]
        return {"items": items, "count": len(items), "total": total, "limit": limit, "offset": offset}
    finally:
        db.close()


@app.get("/cases")
def list_cases(
    authorization: str | None = Header(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    sort_by: str = Query(default="case_id"),
    sort_order: str = Query(default="asc"),
):
    require_auth(authorization)
    db = SessionLocal()
    try:
        allowed = {
            "case_id": SupportCaseRecord.case_id,
            "device_id": SupportCaseRecord.device_id,
            "region": SupportCaseRecord.region,
            "severity": SupportCaseRecord.severity,
            "status": SupportCaseRecord.status,
        }
        if sort_by not in allowed:
            raise HTTPException(status_code=400, detail="invalid sort_by")
        order_col = allowed[sort_by].desc() if sort_order == "desc" else allowed[sort_by].asc()

        total = db.query(SupportCaseRecord).count()
        rows = db.query(SupportCaseRecord).order_by(order_col).offset(offset).limit(limit).all()
        items = [serialize_case(row) for row in rows]
        return {"items": items, "count": len(items), "total": total, "limit": limit, "offset": offset}
    finally:
        db.close()


@app.get("/cases/{case_id}")
def get_case(case_id: str, authorization: str | None = Header(default=None)):
    require_auth(authorization)
    db = SessionLocal()
    try:
        row = db.query(SupportCaseRecord).filter(SupportCaseRecord.case_id == case_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="case not found")
        return serialize_case(row)
    finally:
        db.close()


@app.post("/cases")
async def create_case(case: SupportCase, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_create_update(role)

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            f"{DEVICE_SERVICE_URL}/devices",
            headers={"Authorization": authorization},
        )

    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="failed to reach device service")

    devices = response.json().get("items", [])
    matched = [d for d in devices if d["device_id"] == case.device_id]
    if not matched:
        raise HTTPException(status_code=404, detail="device not found")

    db = SessionLocal()
    try:
        existing = db.query(SupportCaseRecord).filter(SupportCaseRecord.case_id == case.case_id).first()
        if existing:
            raise HTTPException(status_code=409, detail="case already exists")

        row = SupportCaseRecord(
            case_id=case.case_id,
            device_id=case.device_id,
            region=case.region,
            severity=case.severity,
            status=case.status,
            summary=case.summary,
        )
        db.add(row)
        write_audit(db, actor, role, "create", "case", case.case_id, f"Created case with status={case.status}, severity={case.severity}")
        db.commit()
        db.refresh(row)

        return {
            "message": "support case created",
            "case": serialize_case(row),
            "matched_device": matched[0],
        }
    finally:
        db.close()


@app.put("/cases/{case_id}")
def update_case(case_id: str, payload: SupportCaseUpdate, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_create_update(role)
    db = SessionLocal()
    try:
        row = db.query(SupportCaseRecord).filter(SupportCaseRecord.case_id == case_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="case not found")

        changes = []
        if payload.status is not None:
            row.status = payload.status
            changes.append(f"status={payload.status}")
        if payload.severity is not None:
            row.severity = payload.severity
            changes.append(f"severity={payload.severity}")
        if payload.summary is not None:
            row.summary = payload.summary
            changes.append("summary updated")
        if payload.region is not None:
            row.region = payload.region
            changes.append(f"region={payload.region}")

        write_audit(db, actor, role, "update", "case", case_id, ", ".join(changes) if changes else "No fields changed")
        db.commit()
        db.refresh(row)
        return {"message": "support case updated", "case": serialize_case(row)}
    finally:
        db.close()


@app.delete("/cases/{case_id}")
def delete_case(case_id: str, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_admin(role)
    db = SessionLocal()
    try:
        row = db.query(SupportCaseRecord).filter(SupportCaseRecord.case_id == case_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="case not found")

        db.delete(row)
        write_audit(db, actor, role, "delete", "case", case_id, "Deleted support case")
        db.commit()
        return {"message": "support case deleted", "case_id": case_id}
    finally:
        db.close()


@app.get("/")
def root():
    return {"message": "support automation service running"}

@app.get("/test-error")
async def test_error():
    raise HTTPException(status_code=500, detail="synthetic test error")





@app.get("/business-error")
async def business_error():
    finish_metric = timed_transaction(
        status="error",
        user_tier="premium",
        amount=249.99
    )
    try:
        import asyncio
        await asyncio.sleep(1)
        raise HTTPException(status_code=500, detail="simulated business transaction failure")
    finally:
        finish_metric()
