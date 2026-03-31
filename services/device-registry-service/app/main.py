from prometheus_fastapi_instrumentator import Instrumentator
import os
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import FastAPI, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from jose import jwt, JWTError
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.models import Device
from app.otel_business_metrics import timed_transaction

app = FastAPI(title="device-registry-service")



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
ALLOWED_DEVICE_STATUSES = ["active", "inactive", "retired"]
ALLOWED_ROLES = ["viewer", "operator", "admin"]

DEMO_USERS = {
    "viewer": {"password": "viewer123", "role": "viewer"},
    "operator": {"password": "operator123", "role": "operator"},
    "admin": {"password": "admin123", "role": "admin"},
}

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class DeviceRecord(Base):
    __tablename__ = "devices"

    device_id = Column(String, primary_key=True, index=True)
    serial_number = Column(String, nullable=False)
    user_name = Column(String, nullable=False)
    region = Column(String, nullable=False)
    model = Column(String, nullable=False)
    status = Column(String, nullable=False)
    firmware_version = Column(String, nullable=False)


class AuditLogRecord(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(String, nullable=False)
    actor = Column(String, nullable=False)
    role = Column(String, nullable=False)
    action = Column(String, nullable=False)
    service = Column(String, nullable=False)
    resource_type = Column(String, nullable=False)
    resource_id = Column(String, nullable=False)
    details = Column(Text, nullable=False)


class DeviceUpdate(BaseModel):
    serial_number: str | None = None
    user_name: str | None = None
    region: Literal["us-east", "us-west", "eu-west", "ap-south"] | None = None
    model: str | None = None
    status: Literal["active", "inactive", "retired"] | None = None
    firmware_version: str | None = None


class LoginRequest(BaseModel):
    username: str
    password: str


Base.metadata.create_all(bind=engine)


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


def serialize_device(row: DeviceRecord):
    return {
        "device_id": row.device_id,
        "serial_number": row.serial_number,
        "user_name": row.user_name,
        "region": row.region,
        "model": row.model,
        "status": row.status,
        "firmware_version": row.firmware_version,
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
            service="device-registry-service",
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
    return {"status": "ok", "service": "device-registry-service"}


@app.get("/metadata")
def device_metadata():
    return {
        "regions": ALLOWED_REGIONS,
        "statuses": ALLOWED_DEVICE_STATUSES,
        "roles": ALLOWED_ROLES,
        "device_sort_fields": ["device_id", "user_name", "region", "model", "status"],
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


@app.get("/devices")
def list_devices(
    authorization: str | None = Header(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    sort_by: str = Query(default="device_id"),
    sort_order: str = Query(default="asc"),
):
    require_auth(authorization)
    db = SessionLocal()
    try:
        allowed = {
            "device_id": DeviceRecord.device_id,
            "user_name": DeviceRecord.user_name,
            "region": DeviceRecord.region,
            "model": DeviceRecord.model,
            "status": DeviceRecord.status,
        }
        if sort_by not in allowed:
            raise HTTPException(status_code=400, detail="invalid sort_by")
        order_col = allowed[sort_by].desc() if sort_order == "desc" else allowed[sort_by].asc()

        total = db.query(DeviceRecord).count()
        rows = db.query(DeviceRecord).order_by(order_col).offset(offset).limit(limit).all()
        items = [serialize_device(row) for row in rows]
        return {"items": items, "count": len(items), "total": total, "limit": limit, "offset": offset}
    finally:
        db.close()


@app.get("/devices/{device_id}")
def get_device(device_id: str, authorization: str | None = Header(default=None)):
    require_auth(authorization)
    db = SessionLocal()
    try:
        row = db.query(DeviceRecord).filter(DeviceRecord.device_id == device_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="device not found")
        return serialize_device(row)
    finally:
        db.close()


@app.post("/devices")
def register_device(device: Device, authorization: str | None = Header(default=None)):
    finish_metric = timed_transaction(
        status="success",
        user_tier="premium",
        amount=149.99
    )
    actor, role = require_auth(authorization)
    require_create_update(role)
    db = SessionLocal()
    try:
        existing = db.query(DeviceRecord).filter(DeviceRecord.device_id == device.device_id).first()
        if existing:
            raise HTTPException(status_code=409, detail="device already exists")

        row = DeviceRecord(
            device_id=device.device_id,
            serial_number=device.serial_number,
            user_name=device.user_name,
            region=device.region,
            model=device.model,
            status=device.status,
            firmware_version=device.firmware_version,
        )
        db.add(row)
        write_audit(db, actor, role, "create", "device", device.device_id, f"Created device with status={device.status}, region={device.region}")
        db.commit()
        db.refresh(row)
        return {"message": "device registered", "device": serialize_device(row)}
    finally:
        db.close()
        finish_metric()


@app.put("/devices/{device_id}")
def update_device(device_id: str, payload: DeviceUpdate, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_create_update(role)
    db = SessionLocal()
    try:
        row = db.query(DeviceRecord).filter(DeviceRecord.device_id == device_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="device not found")

        changes = []
        if payload.serial_number is not None:
            row.serial_number = payload.serial_number
            changes.append(f"serial_number={payload.serial_number}")
        if payload.user_name is not None:
            row.user_name = payload.user_name
            changes.append(f"user_name={payload.user_name}")
        if payload.region is not None:
            row.region = payload.region
            changes.append(f"region={payload.region}")
        if payload.model is not None:
            row.model = payload.model
            changes.append(f"model={payload.model}")
        if payload.status is not None:
            row.status = payload.status
            changes.append(f"status={payload.status}")
        if payload.firmware_version is not None:
            row.firmware_version = payload.firmware_version
            changes.append(f"firmware_version={payload.firmware_version}")

        write_audit(db, actor, role, "update", "device", device_id, ", ".join(changes) if changes else "No fields changed")
        db.commit()
        db.refresh(row)
        return {"message": "device updated", "device": serialize_device(row)}
    finally:
        db.close()


@app.delete("/devices/{device_id}")
def delete_device(device_id: str, authorization: str | None = Header(default=None)):
    actor, role = require_auth(authorization)
    require_admin(role)
    db = SessionLocal()
    try:
        row = db.query(DeviceRecord).filter(DeviceRecord.device_id == device_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="device not found")

        db.delete(row)
        write_audit(db, actor, role, "delete", "device", device_id, "Deleted device")
        db.commit()
        return {"message": "device deleted", "device_id": device_id}
    finally:
        db.close()


@app.get("/")
def root():
    return {"message": "device registry service running"}


@app.get("/device-business-error")
def device_business_error():
    finish_metric = timed_transaction(
        status="error",
        user_tier="premium",
        amount=149.99
    )
    try:
        raise HTTPException(status_code=500, detail="simulated device business transaction failure")
    finally:
        finish_metric()
