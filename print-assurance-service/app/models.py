from pydantic import BaseModel, Field
from typing import Optional


class PrinterCreate(BaseModel):
    printer_id: str
    location: str
    model: str
    toner_level: int = Field(ge=0, le=100)
    paper_level: int = Field(ge=0, le=100)
    status: str
    jam_count: int = Field(default=0, ge=0)


class PrinterUpdate(BaseModel):
    location: Optional[str] = None
    model: Optional[str] = None
    toner_level: Optional[int] = Field(default=None, ge=0, le=100)
    paper_level: Optional[int] = Field(default=None, ge=0, le=100)
    status: Optional[str] = None
    jam_count: Optional[int] = Field(default=None, ge=0)
