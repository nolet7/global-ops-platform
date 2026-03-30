from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.models import PrinterCreate, PrinterUpdate
from app.store import printers
from app.activity import log_activity

app = FastAPI(title="Print Assurance Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@app.get("/health")
def health():
    return {"status": "ok", "service": "print-assurance-service"}


@app.get("/printers")
def list_printers():
    return {"items": list(printers.values())}


@app.get("/printers/{printer_id}")
def get_printer(printer_id: str):
    printer = printers.get(printer_id)
    if not printer:
        raise HTTPException(status_code=404, detail="printer not found")
    return printer


@app.post("/printers")
def create_printer(payload: PrinterCreate):
    if payload.printer_id in printers:
        raise HTTPException(status_code=400, detail="printer already exists")

    printer = {
        "printer_id": payload.printer_id,
        "location": payload.location,
        "model": payload.model,
        "toner_level": payload.toner_level,
        "paper_level": payload.paper_level,
        "status": payload.status,
        "jam_count": payload.jam_count,
        "last_checked": utc_now_iso(),
    }

    printers[payload.printer_id] = printer

    log_activity(
        actor="admin",
        role="admin",
        action="create",
        resource_type="printer",
        resource_id=payload.printer_id,
        details=(
            f"Created printer with status={payload.status}, "
            f"toner_level={payload.toner_level}, "
            f"paper_level={payload.paper_level}, "
            f"jam_count={payload.jam_count}"
        ),
    )

    return {"message": "printer created", "printer": printer}


@app.put("/printers/{printer_id}")
def update_printer(printer_id: str, payload: PrinterUpdate):
    printer = printers.get(printer_id)
    if not printer:
        raise HTTPException(status_code=404, detail="printer not found")

    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        return {"message": "no changes provided", "printer": printer}

    for key, value in update_data.items():
        printer[key] = value

    printer["last_checked"] = utc_now_iso()
    printers[printer_id] = printer

    details = ", ".join([f"{k}={v}" for k, v in update_data.items()])

    log_activity(
        actor="admin",
        role="admin",
        action="update",
        resource_type="printer",
        resource_id=printer_id,
        details=details or "updated printer",
    )

    return {"message": "printer updated", "printer": printer}


@app.delete("/printers/{printer_id}")
def delete_printer(printer_id: str):
    printer = printers.pop(printer_id, None)
    if not printer:
        raise HTTPException(status_code=404, detail="printer not found")

    log_activity(
        actor="admin",
        role="admin",
        action="delete",
        resource_type="printer",
        resource_id=printer_id,
        details="Deleted printer record",
    )

    return {"message": "printer deleted", "printer_id": printer_id}
