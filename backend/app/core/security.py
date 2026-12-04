"""Password hashing (scrypt, standard library) and JWT access tokens."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time

import jwt

from app.core.config import JWT_EXPIRE_MINUTES, JWT_SECRET

_N, _R, _P = 2**14, 8, 1


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(dk).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_b64, hash_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        salt, expected = base64.b64decode(salt_b64), base64.b64decode(hash_b64)
        dk = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=len(expected))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(dk, expected)


def create_token(user_id: str, minutes: int | None = None) -> str:
    now = int(time.time())
    exp = now + 60 * (JWT_EXPIRE_MINUTES if minutes is None else minutes)
    return jwt.encode({"sub": user_id, "iat": now, "exp": exp}, JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> str | None:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"], options={"require": ["exp", "sub"]})["sub"]
    except jwt.PyJWTError:
        return None
