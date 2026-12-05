import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
import jwt

ISSUER = "auth-service"
AUDIENCE = "task-api" 
LIFETIME = timedelta(minutes=15)
PRIVATE_KEY_PATH = Path(__file__).parent.parent / "keys" / "private.pem"


def main():
    user = sys.argv[1] if len(sys.argv) > 1 else "ana"
    role = [sys.argv[2]] if len(sys.argv) > 2 else []

    private_key = PRIVATE_KEY_PATH.read_text()

    now = datetime.now(timezone.utc)
    payload = {
        "iss": ISSUER,
        "sub": user,
        "aud": AUDIENCE,
        "roles": role,
        "iat": now,
        "exp": now+LIFETIME,
    }

    token = jwt.encode(payload, private_key, algorithm="RS256")
    print(token)


if __name__ == "__main__":
    main()