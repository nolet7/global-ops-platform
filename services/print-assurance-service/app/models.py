from typing import Literal
from pydantic import BaseModel

RegionType = Literal["us-east", "us-west", "eu-west", "ap-south"]
QueueStatusType = Literal["healthy", "degraded", "offline", "jammed"]
PrinterStatusType = Literal["online", "warning", "offline"]

class PrinterRecordIn(BaseModel):
    printer_id: str
    site_name: str
    region: RegionType
    queue_status: QueueStatusType
    printer_status: PrinterStatusType
    toner_level: int
    failed_jobs: int
    model: str
