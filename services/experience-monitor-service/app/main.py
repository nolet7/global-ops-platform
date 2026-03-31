from prometheus_fastapi_instrumentator import Instrumentator
import os
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import FastAPI, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import Column, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

app = FastAPI(title="experience-monitor-service")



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
ALLOWED_STATUS = ["healthy", "degraded", "down"]
ALLOWED_ROLES = ["viewer", "operator", "admin"]

DEMO_USERS = {
    "viewer": {"password": "viewer123", "role": "viewer"},
    "operator": {"password": "operator123", "role": "operator"},
    "admin": {"password": "admin123", "role": "admin"},
}

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class ExperienceRecord(Base):
    __tablename__ = "experience_monitor_records"

    endpoint_id = Column(String, primary_key=True, index=True)
    app_name = Column(String, nullable=False)
    region = Column(String, nullable=False)
    status = Column(String, nullable=False)
    latency_ms = Column(Float, nullable=False)
    availability_pct = Column(Float, nullable=False)
    error_rate_pct = Column(Float, nullable=False)
    active_users = Column(Integer, nullable=False)


class AuditLogRecord(Base):
    __tablename__ = "experience_audit_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(String, nullable=False)
    actor = Column(String, nullable=False)
    role = Column(String, nullable=False)
    action = Column(String, nullable=False)
    service = Column(String, nullable=False)
    resource_type = Column(String, nullable=False)
    resource_id = Column(String, nullable=False)
    details = Column(Text, nullable=False)


class ExperienceIn(BaseModel):
    endpoint_id: str
    app_name: str
    region: Literal["us-east", "us-west", "eu-west", "ap-south"]
    status: Literal["healthy", "degraded", "down"]
    latency_ms: float
    availability_pct: float
    error_rate_pct: float
    active_users: int


class ExperienceUpdate(BaseModel):
    app_name: str | None = None
    region: Literal["us-east", "us-west", "eu-west", "ap-south"] | None = None
    status: Literal["healthy", "degraded", "down"] | None = None
    latency_ms: float | None = None
    availability_pct: float | None = None
    error_rate_pct: float | None = None
    active_users: int | None = None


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


def validate_metrics(latency_ms: float, availability_pct: float, error_rate_pct: float, active_users: int):
    if latency_ms < 0:
        raise HTTPException(status_code=400, detail="latency_ms must be 0 or higher")
    if not (0 <= availability_pct <= 100):
        raise HTTPException(status_code=400, detail="availability_pct must be between 0 and 100")
    if not (0 <= error_rate_pct <= 100):
        raise HTTPException(status_code=400, detail="error_rate_pct must be between 0 and 100")
    if active_users < 0:
        raise HTTPException(status_code=400, detail="active_users must be 0 or higher")


def serialize_record(row: ExperienceRecord):
    return {
        "endpoint_id": row.endpoint_id,
        "app_name": row.app_name,
        "region": row.region,
        "status": row.status,
        "latency_ms": row.latency_ms,
        "availability_pct": row.availability_pct,
        "error_rate_pct": row.error_rate_pct,
        "active_users": row.active_users,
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
            service="experience-monitor-service",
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
    return {"status": "ok", "service": "experience-monitor-service"}


@app.get("/metadata")
def metadata():
    return {
        "regions": ALLOWED_REGIONS,
        "statuses": ALLOWED_STATUS,
        "roles": ALLOWED_ROLES,
        "experience_sort_fields": ["endpoint_id", "app_name", "region", "status", "latency_ms", "availability_pct", "error_rate_pct", "active_users"],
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


@app.get("/experiences")
def list_experiences(
    authorization: str | None = Header(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    sort_by: str = Query(default="endpoint_id"),
    sort_order: str = Query(default="asc"),
):
    require_auth(authorization)
    db = SessionLocal()
    try:
        allowed = {
            "endpoint_id": ExperienceRecord.endpoint_id,
            "app_name": ExperienceRecord.app_name,
            "region": ExperienceRecord.region,
            "status": ExperienceRecord.status,
            "latency_ms": ExperienceRecord.latency_ms,
            "availability_pct": ExperienceRecord.availability_pct,
            "error_rate_pct": ExperienceRecord.error_rate_pct,
            "active_users": ExperienceRecord.active_users,
        }
        if sort_by not in allowed:
            raise HTTPException(status_code=400, detail="invalid sort_by")
        order_col = allowed[sort_by].desc() if sort_order == "desc" else allowed[sort_by].asc()
        total = db.query(ExperienceRecord).count()
        rows = db.query(ExperienceRecord).order_by(order_col).offset(offset).limit(limit).all()
        items = [serialize_record(row) for row in rows]
        return {"items": items, "count": len(items), "total": total, "limit": limit, "offset": offset}
    finally:
        db.close()


@app.get("/experiences/{endpoint_id}")
def get_experience(endpoint_id: str, authorization: str | None = Header(default=None)):
    require_auth(authorization)
    db = SessionLocal()
    try:
        row = db.query(ExperienceRecord).filter(ExperienceRecord.endpoint_id == endpoint_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="experience record not found")
        return serialize_record(row)
    finally:
        db.close()


@app.post("/experiences")
def create_experience(payload: ExperienceIn, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_create_update(role)
    validate_metrics(payload.latency_ms, payload.availability_pct, payload.error_rate_pct, payload.active_users)

    db = SessionLocal()
    try:
        existing = db.query(ExperienceRecord).filter(ExperienceRecord.endpoint_id == payload.endpoint_id).first()
        if existing:
            raise HTTPException(status_code=409, detail="experience record already exists")

        row = ExperienceRecord(
            endpoint_id=payload.endpoint_id,
            app_name=payload.app_name,
            region=payload.region,
            status=payload.status,
            latency_ms=payload.latency_ms,
            availability_pct=payload.availability_pct,
            error_rate_pct=payload.error_rate_pct,
            active_users=payload.active_users,
        )
        db.add(row)
        write_audit(
            db,
            actor,
            role,
            "create",
            "experience",
            payload.endpoint_id,
            f"Created experience with status={payload.status}, latency_ms={payload.latency_ms}, availability_pct={payload.availability_pct}",
        )
        db.commit()
        db.refresh(row)
        return {"message": "experience created", "experience": serialize_record(row)}
    finally:
        db.close()


@app.put("/experiences/{endpoint_id}")
def update_experience(endpoint_id: str, payload: ExperienceUpdate, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_create_update(role)

    db = SessionLocal()
    try:
        row = db.query(ExperienceRecord).filter(ExperienceRecord.endpoint_id == endpoint_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="experience record not found")

        changes = []

        if payload.app_name is not None:
            row.app_name = payload.app_name
            changes.append(f"app_name={payload.app_name}")
        if payload.region is not None:
            row.region = payload.region
            changes.append(f"region={payload.region}")
        if payload.status is not None:
            row.status = payload.status
            changes.append(f"status={payload.status}")
        if payload.latency_ms is not None:
            if payload.latency_ms < 0:
                raise HTTPException(status_code=400, detail="latency_ms must be 0 or higher")
            row.latency_ms = payload.latency_ms
            changes.append(f"latency_ms={payload.latency_ms}")
        if payload.availability_pct is not None:
            if not (0 <= payload.availability_pct <= 100):
                raise HTTPException(status_code=400, detail="availability_pct must be between 0 and 100")
            row.availability_pct = payload.availability_pct
            changes.append(f"availability_pct={payload.availability_pct}")
        if payload.error_rate_pct is not None:
            if not (0 <= payload.error_rate_pct <= 100):
                raise HTTPException(status_code=400, detail="error_rate_pct must be between 0 and 100")
            row.error_rate_pct = payload.error_rate_pct
            changes.append(f"error_rate_pct={payload.error_rate_pct}")
        if payload.active_users is not None:
            if payload.active_users < 0:
                raise HTTPException(status_code=400, detail="active_users must be 0 or higher")
            row.active_users = payload.active_users
            changes.append(f"active_users={payload.active_users}")

        write_audit(
            db,
            actor,
            role,
            "update",
            "experience",
            endpoint_id,
            ", ".join(changes) if changes else "No fields changed",
        )
        db.commit()
        db.refresh(row)
        return {"message": "experience updated", "experience": serialize_record(row)}
    finally:
        db.close()


@app.delete("/experiences/{endpoint_id}")
def delete_experience(endpoint_id: str, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_admin(role)

    db = SessionLocal()
    try:
        row = db.query(ExperienceRecord).filter(ExperienceRecord.endpoint_id == endpoint_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="experience record not found")

        db.delete(row)
        write_audit(db, actor, role, "delete", "experience", endpoint_id, "Deleted experience record")
        db.commit()
        return {"message": "experience deleted", "endpoint_id": endpoint_id}
    finally:
        db.close()


@app.get("/")
def root():
    return {"message": "experience monitor service running"}
