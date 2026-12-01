"""JobBoard security event detector."""

import json
import sys
from datetime import datetime, timezone

RULES = {
    "login_blocked": ("high", "brute_force"),
    "brute_force_detected": ("high", "brute_force"),
    "access_denied": ("medium", "unauthorized_access"),
    "upload_rejected": ("medium", "invalid_file_upload"),
    "csrf_rejected": ("medium", "csrf_rejected"),
}

for line in sys.stdin:
    start = line.find("{")

    if start < 0:
        continue

    try:
        record = json.loads(line[start:])
    except ValueError:
        continue

    if not isinstance(record, dict):
        continue

    event = record.get("event")

    if not isinstance(event, str) or event not in RULES:
        continue

    severity, category = RULES[event]

    alert = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "alert": "jobboard_suspicious_activity",
        "severity": severity,
        "category": category,
        "event": event,
        "correlation_id": record.get("correlation_id"),
        "source": "jobboard"
    }

    print(json.dumps(alert), flush=True)
