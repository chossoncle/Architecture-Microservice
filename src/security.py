import os
from pathlib import Path

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from dataclasses import dataclass

@dataclass
class CurrentUser:
    id: str
    roles: list[str]

    @property
    def is_admin(self) -> bool:
        return "admin" in self.roles

PUBLIC_KEY_PATH = Path(os.getenv("JWT_PUBLIC_KEY_PATH", Path(__file__).parent.parent /"keys"/"public.pem"))
PUBLIC_KEY = PUBLIC_KEY_PATH.read_text()
ISSUER = os.getenv("JWT_ISSUER", "auth-service")
AUDIENCE = os.getenv("JWT_AUDIENCE", "task-api")
bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="token is missing",
            headers={"WWW-Authenticate" : "Bearer"},
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            PUBLIC_KEY,
            algorithms=["RS256"],
            audience=AUDIENCE,
            issuer=ISSUER,
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate" : "Bearer"},
        )

    return CurrentUser(
        id=payload["sub"],
        roles=payload.get("roles", [])
    )