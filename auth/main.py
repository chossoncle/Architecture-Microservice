import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import jwt
from fastapi import FastAPI, HTTPException, Query, status
import base64
import hashlib
import secrets
from urllib.parse import urlencode
from fastapi.responses import RedirectResponse
import httpx
from jwt import PyJWKClient


PRIVATE_KEY_PATH = Path(os.getenv("JWT_PRIVATE_KEY_PATH", Path(__file__).parent.parent /"keys"/"private.pem"))
PRIVATE_KEY = PRIVATE_KEY_PATH.read_text()
ISSUER = os.getenv("JWT_ISSUER", "auth-service")
AUDIENCE = os.getenv("JWT_AUDIENCE", "task-api")
LIFETIME = timedelta(minutes=15)


USERS = {}

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI")
GOOGLE_AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
GOOGLE_JWKS_URI = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ["https://accounts.google.com", "accounts.google.com"]
ADMIN_EMAILS = {
    email.strip()
    for email in os.getenv("ADMIN_EMAILS", "").split(",")
    if email.strip()
}

google_jwks = PyJWKClient(GOOGLE_JWKS_URI)

PENDING_LOGINS: dict[str, str] = {}

app = FastAPI()


def issue_token(user_id: str, roles: list[str]) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "iss": ISSUER,
        "sub": user_id,
        "aud": AUDIENCE,
        "roles": roles,
        "iat": now,
        "exp": now+LIFETIME,
    }
    token = jwt.encode(payload, PRIVATE_KEY, algorithm="RS256")
    return token


@app.get("/login")
def login():
    state = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(64)
    empreinte_brute = hashlib.sha256(code_verifier.encode()).digest()
    code_challenge = base64.urlsafe_b64encode(empreinte_brute).rstrip(b"=").decode()

    PENDING_LOGINS[state] = code_verifier

    params = {
        "response_type": "code",
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "scope": "openid email profile",
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    url = GOOGLE_AUTHORIZATION_ENDPOINT + "?" + urlencode(params)
    return RedirectResponse(url, status_code=302)


@app.get("/callback")
def callback(code: str, state: str):
    code_verifier = PENDING_LOGINS.pop(state, None)
    if code_verifier is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="unknown or expired state",
        )

    response = httpx.post(
        GOOGLE_TOKEN_ENDPOINT,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": GOOGLE_REDIRECT_URI,
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "code_verifier": code_verifier,
        },
    )
    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=response.json(),
        )

    google_tokens = response.json()
    id_token = google_tokens["id_token"]

    try:
        signing_key = google_jwks.get_signing_key_from_jwt(id_token)
        claims = jwt.decode(
            id_token,
            signing_key.key,
            algorithms=["RS256"],
            audience=GOOGLE_CLIENT_ID,
            issuer=GOOGLE_ISSUERS,
        )
    except (jwt.PyJWKClientError, jwt.InvalidTokenError) as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"invalid Google ID token: {e}",
        )
    user_id = claims["sub"]
    email = claims.get("email")
    is_admin = email in ADMIN_EMAILS and claims.get("email_verified")
    if user_id not in USERS:
        USERS[user_id] = {
            "name": claims.get("name"),
            "email": email,
            "roles": ["admin"] if is_admin else []
        }
    return {"token": issue_token(user_id, USERS[user_id].get("roles"))}