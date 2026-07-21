"""Security utilities."""

import hashlib
import secrets
from typing import Optional

from fastapi import HTTPException, status, Security
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


class APIKeyManager:
    """Simple in-memory API key manager."""

    _keys = {}

    @classmethod
    def generate_key(cls) -> str:
        """Generate a secure API key."""
        return secrets.token_urlsafe(32)

    @classmethod
    def hash_key(cls, api_key: str) -> str:
        """Hash an API key for storage."""
        return hashlib.sha256(api_key.encode()).hexdigest()

    @classmethod
    def register_key(cls, api_key: str, user_id: str = "default") -> None:
        """Register an API key."""
        cls._keys[cls.hash_key(api_key)] = user_id

    @classmethod
    def verify_key(cls, api_key: str) -> bool:
        """Verify an API key."""
        if not api_key:
            return False
        hashed = cls.hash_key(api_key)
        return hashed in cls._keys


# Generate a default key for development
_default_key = APIKeyManager.generate_key()
APIKeyManager.register_key(_default_key, "default_user")


def generate_api_key() -> str:
    """Generate a secure API key."""
    return APIKeyManager.generate_key()


def hash_api_key(api_key: str) -> str:
    """Hash an API key for storage."""
    return APIKeyManager.hash_key(api_key)


async def verify_api_key(api_key: str) -> bool:
    """Verify an API key."""
    return APIKeyManager.verify_key(api_key)


async def get_current_user(api_key: str = Security(api_key_header)) -> str:
    """
    Get current user from API key.

    In production, this should verify against a database.
    For now, we accept any non-empty API key or use a default.
    """
    if api_key and await verify_api_key(api_key):
        return "authenticated_user"
    # In development, allow requests without API key
    return "anonymous_user"
