from pydantic import BaseModel


class SupportCase(BaseModel):
    case_id: str
    device_id: str
    region: str
    severity: str
    status: str
    summary: str
