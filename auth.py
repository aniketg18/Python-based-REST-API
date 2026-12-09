
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pymongo import ReturnDocument

from database import users_collection


password_hash = PasswordHash.recommended()

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is missing from .env")


bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Convert a plain password into a secure password hash."""
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Check a submitted password against its stored hash."""
    return password_hash.verify(password, hashed_password)


def _create_token(
    user_id: str,
    token_type: str,
    expires_delta: timedelta,
) -> str:
    """Create a signed JWT with a specific purpose and expiration."""
    now = datetime.now(timezone.utc)

    payload = {
        "sub": user_id,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
        "jti": secrets.token_urlsafe(16),
    }

    return jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


def create_access_token(user_id: str) -> str:
    """Create a short-lived access token."""
    return _create_token(
        user_id,
        "access",
        timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(user_id: str) -> str:
    """Create a longer-lived refresh token."""
    return _create_token(
        user_id,
        "refresh",
        timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    )


def hash_refresh_token(token: str) -> str:
    """Create a one-way hash for storing a refresh token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def rotate_refresh_token(refresh_token: str) -> dict:
    """Validate a refresh token and replace it with a new token pair."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired refresh token.",
    )

    try:
        payload = jwt.decode(
            refresh_token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
        )
    except jwt.InvalidTokenError:
        raise unauthorized from None

    user_id = payload.get("sub")

    if (
        payload.get("type") != "refresh"
        or not isinstance(user_id, str)
        or not ObjectId.is_valid(user_id)
    ):
        raise unauthorized

    old_token_hash = hash_refresh_token(refresh_token)

    # Generate a replacement pair before atomically consuming the old token.
    new_access_token = create_access_token(user_id)
    new_refresh_token = create_refresh_token(user_id)

    user = users_collection.find_one_and_update(
        {
            "_id": ObjectId(user_id),
            "refresh_token_hash": old_token_hash,
        },
        {
            "$set": {
                "refresh_token_hash": hash_refresh_token(new_refresh_token),
            }
        },
        return_document=ReturnDocument.AFTER,
    )

    if user is None:
        raise unauthorized

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }


def revoke_refresh_token(user_id: str, refresh_token: str) -> bool:
    """Revoke the current refresh token if it matches the stored hash."""
    result = users_collection.update_one(
        {
            "_id": ObjectId(user_id),
            "refresh_token_hash": hash_refresh_token(refresh_token),
        },
        {"$unset": {"refresh_token_hash": ""}},
    )

    return result.modified_count == 1


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    """Validate an access token and retrieve its user from MongoDB."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized

    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
        )

        user_id = payload.get("sub")

        if (
            payload.get("type") != "access"
            or not isinstance(user_id, str)
            or not ObjectId.is_valid(user_id)
        ):
            raise unauthorized

    except jwt.InvalidTokenError:
        raise unauthorized from None

    user = users_collection.find_one({"_id": ObjectId(user_id)})

    if user is None:
        raise unauthorized

    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "role": user["role"],
    }


def require_admin(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Allow access only to users with the admin role."""
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role required.",
        )

    return current_user
