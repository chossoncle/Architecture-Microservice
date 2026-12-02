import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from fastapi import FastAPI, HTTPException, Query, status


PRIVATE_KEY_PATH = Path(os.getenv("JWT_PRIVATE_KEY_PATH", Path(__file__).parent.parent /"keys"/"private.pem"))
PRIVATE_KEY = PRIVATE_KEY_PATH.read_text()
ISSUER = os.getenv("JWT_ISSUER", "auth-service")
AUDIENCE = os.getenv("JWT_AUDIENCE", "task-api")
LIFETIME = timedelta(minutes=15)


USERS = {
    "ana": {"name" : "ana"},
    "tom": {"name" : "tom"},
}

app = FastAPI()


def issue_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "iss": ISSUER,
        "sub": user_id,
        "aud": AUDIENCE,
        "iat": now,
        "exp": now+LIFETIME,
    }
    token = jwt.encode(payload, PRIVATE_KEY, algorithm="RS256")
    return token


@app.get("/dev-login")
def dev_login(user_id : str = Query(alias="as")):
    if user_id not in USERS:
        raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="unknown user",
            )
    return {"token" : issue_token(user_id)}