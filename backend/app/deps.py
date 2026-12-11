from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hmac

import jwt
from fastapi import HTTPException, Request, status

from app.config import get_settings

COOKIE_NAME = "vamos_token"


def verify_admin_password(password: str) -> bool:
    expected = get_settings().admin_password
    return hmac.compare_digest(password.encode("utf-8"), expected.encode("utf-8"))


def create_access_token() -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "admin",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=settings.jwt_expire_days)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_token(token: str) -> bool:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        return payload.get("sub") == "admin"
    except jwt.PyJWTError:
        return False


def extract_token(request: Request) -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip()
    return request.cookies.get(COOKIE_NAME)


def is_admin_request(request: Request) -> bool:
    token = extract_token(request)
    return bool(token and decode_token(token))


async def require_admin(request: Request) -> str:
    if not is_admin_request(request):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="需要管理员登录",
        )
    return "admin"


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    return request.client.host if request.client else "unknown"
