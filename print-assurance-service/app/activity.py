import os
import requests

OPERATIONS_ACTIVITY_URL = os.getenv("OPERATIONS_ACTIVITY_URL", "http://host.docker.internal:8006/activity")


def log_activity(actor: str, role: str, action: str, resource_type: str, resource_id: str, details: str) -> None:
    payload = {
        "service": "print-assurance-service",
        "actor": actor,
        "role": role,
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "details": details,
    }

    try:
        requests.post(OPERATIONS_ACTIVITY_URL, json=payload, timeout=2)
    except Exception:
        pass
