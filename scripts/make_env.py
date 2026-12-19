"""Create .env with random local secrets, once. Keeps an existing file."""

import json
import secrets
from pathlib import Path

from clustermedic.security.authz import hash_key

path = Path(__file__).resolve().parents[1] / ".env"
if path.exists():
    print(".env already exists, keeping it")
else:
    key = secrets.token_urlsafe(32)
    lines = {
        "CLUSTERMEDIC_API_KEY": key,  # used by the demo and the load test; has the admin role
        "CLUSTERMEDIC_API_KEYS": json.dumps({hash_key(key): {"name": "local-admin", "role": "admin"}}),
        "CLUSTERMEDIC_SESSION_SECRET": secrets.token_urlsafe(48),
        "CLUSTERMEDIC_EXECUTOR_TOKEN": secrets.token_urlsafe(32),
        "POSTGRES_PASSWORD": secrets.token_urlsafe(24),
    }
    path.write_text("".join(f"{k}='{v}'\n" for k, v in lines.items()), encoding="utf-8", newline="\n")
    print("wrote .env with new random secrets")
