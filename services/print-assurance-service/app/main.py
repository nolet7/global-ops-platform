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

app = FastAPI(title="print-assurance-service")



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

POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")
POSTGRES_DB = os.getenv("POSTGRES_DB", "global_ops")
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
ALLOWED_QUEUE_STATUSES = ["healthy", "degraded", "offline", "jammed"]
ALLOWED_PRINTER_STATUSES = ["online", "warning", "offline"]
ALLOWED_ROLES = ["viewer", "operator", "admin"]

DEMO_USERS = {
    "viewer": {"password": "viewer123", "role": "viewer"},
    "operator": {"password": "operator123", "role": "operator"},
    "admin": {"password": "admin123", "role": "admin"},
}

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class PrinterRecord(Base):
    __tablename__ = "print_assurance_records"

    printer_id = Column(String, primary_key=True, index=True)
    site_name = Column(String, nullable=False)
    region = Column(String, nullable=False)
    queue_status = Column(String, nullable=False)
    printer_status = Column(String, nullable=False)
    toner_level = Column(Integer, nullable=False)
    failed_jobs = Column(Integer, nullable=False)
    model = Column(String, nullable=False)


class AuditLogRecord(Base):
    __tablename__ = "print_audit_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(String, nullable=False)
    actor = Column(String, nullable=False)
    role = Column(String, nullable=False)
    action = Column(String, nullable=False)
    service = Column(String, nullable=False)
    resource_type = Column(String, nullable=False)
    resource_id = Column(String, nullable=False)
    details = Column(Text, nullable=False)


class PrinterRecordIn(BaseModel):
    printer_id: str
    site_name: str
    region: Literal["us-east", "us-west", "eu-west", "ap-south"]
    queue_status: Literal["healthy", "degraded", "offline", "jammed"]
    printer_status: Literal["online", "warning", "offline"]
    toner_level: int
    failed_jobs: int
    model: str


class PrintRecordUpdate(BaseModel):
    site_name: str | None = None
    region: Literal["us-east", "us-west", "eu-west", "ap-south"] | None = None
    queue_status: Literal["healthy", "degraded", "offline", "jammed"] | None = None
    printer_status: Literal["online", "warning", "offline"] | None = None
    toner_level: int | None = None
    failed_jobs: int | None = None
    model: str | None = None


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


def serialize_printer(row: PrinterRecord):
    return {
        "printer_id": row.printer_id,
        "site_name": row.site_name,
        "region": row.region,
        "queue_status": row.queue_status,
        "printer_status": row.printer_status,
        "toner_level": row.toner_level,
        "failed_jobs": row.failed_jobs,
        "model": row.model,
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
            service="print-assurance-service",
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
    return {"status": "ok", "service": "print-assurance-service"}


@app.get("/metadata")
def metadata():
    return {
        "regions": ALLOWED_REGIONS,
        "queue_statuses": ALLOWED_QUEUE_STATUSES,
        "printer_statuses": ALLOWED_PRINTER_STATUSES,
        "roles": ALLOWED_ROLES,
        "print_sort_fields": ["printer_id", "site_name", "region", "queue_status", "printer_status", "toner_level", "failed_jobs"],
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


@app.get("/printers")
def list_printers(
    authorization: str | None = Header(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    sort_by: str = Query(default="printer_id"),
    sort_order: str = Query(default="asc"),
):
    require_auth(authorization)
    db = SessionLocal()
    try:
        allowed = {
            "printer_id": PrinterRecord.printer_id,
            "site_name": PrinterRecord.site_name,
            "region": PrinterRecord.region,
            "queue_status": PrinterRecord.queue_status,
            "printer_status": PrinterRecord.printer_status,
            "toner_level": PrinterRecord.toner_level,
            "failed_jobs": PrinterRecord.failed_jobs,
        }
        if sort_by not in allowed:
            raise HTTPException(status_code=400, detail="invalid sort_by")
        order_col = allowed[sort_by].desc() if sort_order == "desc" else allowed[sort_by].asc()
        total = db.query(PrinterRecord).count()
        rows = db.query(PrinterRecord).order_by(order_col).offset(offset).limit(limit).all()
        items = [serialize_printer(row) for row in rows]
        return {"items": items, "count": len(items), "total": total, "limit": limit, "offset": offset}
    finally:
        db.close()


@app.get("/printers/{printer_id}")
def get_printer(printer_id: str, authorization: str | None = Header(default=None)):
    require_auth(authorization)
    db = SessionLocal()
    try:
        row = db.query(PrinterRecord).filter(PrinterRecord.printer_id == printer_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="printer not found")
        return serialize_printer(row)
    finally:
        db.close()


@app.post("/printers")
def create_printer(payload: PrinterRecordIn, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_create_update(role)

    if payload.toner_level < 0 or payload.toner_level > 100:
        raise HTTPException(status_code=400, detail="toner_level must be between 0 and 100")
    if payload.failed_jobs < 0:
        raise HTTPException(status_code=400, detail="failed_jobs must be 0 or higher")

    db = SessionLocal()
    try:
        existing = db.query(PrinterRecord).filter(PrinterRecord.printer_id == payload.printer_id).first()
        if existing:
            raise HTTPException(status_code=409, detail="printer already exists")

        row = PrinterRecord(
            printer_id=payload.printer_id,
            site_name=payload.site_name,
            region=payload.region,
            queue_status=payload.queue_status,
            printer_status=payload.printer_status,
            toner_level=payload.toner_level,
            failed_jobs=payload.failed_jobs,
            model=payload.model,
        )
        db.add(row)
        write_audit(
            db,
            actor,
            role,
            "create",
            "printer",
            payload.printer_id,
            f"Created printer with queue_status={payload.queue_status}, printer_status={payload.printer_status}, toner={payload.toner_level}",
        )
        db.commit()
        db.refresh(row)
        return {"message": "printer created", "printer": serialize_printer(row)}
    finally:
        db.close()


@app.put("/printers/{printer_id}")
def update_printer(printer_id: str, payload: PrintRecordUpdate, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_create_update(role)

    db = SessionLocal()
    try:
        row = db.query(PrinterRecord).filter(PrinterRecord.printer_id == printer_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="printer not found")

        changes = []

        if payload.site_name is not None:
            row.site_name = payload.site_name
            changes.append(f"site_name={payload.site_name}")
        if payload.region is not None:
            row.region = payload.region
            changes.append(f"region={payload.region}")
        if payload.queue_status is not None:
            row.queue_status = payload.queue_status
            changes.append(f"queue_status={payload.queue_status}")
        if payload.printer_status is not None:
            row.printer_status = payload.printer_status
            changes.append(f"printer_status={payload.printer_status}")
        if payload.toner_level is not None:
            if payload.toner_level < 0 or payload.toner_level > 100:
                raise HTTPException(status_code=400, detail="toner_level must be between 0 and 100")
            row.toner_level = payload.toner_level
            changes.append(f"toner_level={payload.toner_level}")
        if payload.failed_jobs is not None:
            if payload.failed_jobs < 0:
                raise HTTPException(status_code=400, detail="failed_jobs must be 0 or higher")
            row.failed_jobs = payload.failed_jobs
            changes.append(f"failed_jobs={payload.failed_jobs}")
        if payload.model is not None:
            row.model = payload.model
            changes.append(f"model={payload.model}")

        write_audit(
            db,
            actor,
            role,
            "update",
            "printer",
            printer_id,
            ", ".join(changes) if changes else "No fields changed",
        )

        db.commit()
        db.refresh(row)
        return {"message": "printer updated", "printer": serialize_printer(row)}
    finally:
        db.close()


@app.delete("/printers/{printer_id}")
def delete_printer(printer_id: str, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_admin(role)

    db = SessionLocal()
    try:
        row = db.query(PrinterRecord).filter(PrinterRecord.printer_id == printer_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="printer not found")

        db.delete(row)
        write_audit(db, actor, role, "delete", "printer", printer_id, "Deleted printer")
        db.commit()
        return {"message": "printer deleted", "printer_id": printer_id}
    finally:
        db.close()


@app.get("/")
def root():
    return {"message": "print assurance service running"}
