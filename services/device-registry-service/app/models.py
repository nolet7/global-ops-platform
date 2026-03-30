from pydantic import BaseModel


class Device(BaseModel):
    device_id: str
    serial_number: str
    user_name: str
    region: str
    model: str
    status: str
    firmware_version: str
