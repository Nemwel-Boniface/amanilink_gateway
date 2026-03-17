from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone
from jose import JWTError
from typing import Tuple, Optional
import redis.asyncio as redis

from amanilink_gateway.repositories.user_repo import UserRepository
from amanilink_gateway.schemas.user import UserCreate
from amanilink_gateway.utils.security import (
    verify_password, 
    create_jwt_token, 
    token_expires_in_seconds_from_payload, 
    decode_token
)
from amanilink_gateway.core.config import settings
from amanilink_gateway.utils.logging import logger

class TokenBlacklist:
    """
    Manages JWT revocation.
    Uses Redis for distributed blacklisting with automatic TTL expiry.
    Falls back to in-memory storage for local development without Redis.
    """
    def __init__(self, redis_url: str | None = None):
        self._redis_url = redis_url
        self._redis: Optional[redis.Redis] = None
        self._in_memory = {}  # Fallback: jti -> expiry_ts

    async def init(self):
        if self._redis_url:
            try:
                self._redis = redis.from_url(
                    self._redis_url, 
                    encoding="utf-8", 
                    decode_responses=True
                )
                await self._redis.ping()
                logger.info("Redis blacklist initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}. Falling back to in-memory.")

    async def close(self):
        if self._redis:
            await self._redis.close()

    async def is_blacklisted(self, jti: str) -> bool:
        if self._redis:
            return await self._redis.get(f"blacklist:{jti}") is not None
        
        expiry = self._in_memory.get(jti)
        if not expiry:
            return False
        
        if expiry < int(datetime.now(timezone.utc).timestamp()):
            del self._in_memory[jti]
            return False
        return True

    async def add(self, jti: str, expires_at_ts: int):
        now_ts = int(datetime.now(timezone.utc).timestamp())
        ttl = max(0, expires_at_ts - now_ts)
        
        if self._redis:
            await self._redis.set(f"blacklist:{jti}", "1", ex=ttl)
        else:
            self._in_memory[jti] = expires_at_ts

# Global instance initialized during app startup
_blacklist = TokenBlacklist(redis_url=settings.REDIS_URL)

class AuthService:
    def __init__(self, db: AsyncSession):
        self.user_repo = UserRepository(db)

    async def register_user(self, payload: UserCreate):
        existing = await self.user_repo.get_by_email(payload.email)
        if existing:
            raise ValueError("Email already registered")
        
        return await self.user_repo.create_user(
            username=payload.username,
            email=payload.email,
            password=payload.password,
            first_name=payload.first_name,
            last_name=payload.last_name,
        )

    async def authenticate_user(self, email: str, password: str):
        user = await self.user_repo.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            return None
        if not user.is_active:
            return None
        return user

    async def create_tokens_for_user(self, user) -> Tuple[str, str]:
        access = create_jwt_token(str(user.id), token_type="access")
        refresh = create_jwt_token(str(user.id), token_type="refresh")
        return access, refresh

    async def logout(self, access_token: str | None, refresh_token: str | None):
        """Revoke tokens by adding their unique JTI to the blacklist."""
        for token in [access_token, refresh_token]:
            if token:
                try:
                    payload = decode_token(token)
                    await _blacklist.add(payload["jti"], payload["exp"])
                except JWTError:
                    continue

    async def refresh_tokens(self, refresh_token: str) -> Tuple[str, str]:
        """
        Validates refresh token and issues a new pair.
        Implements Token Rotation if configured.
        """
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise JWTError("Invalid token type")
        
        if await _blacklist.is_blacklisted(payload["jti"]):
            raise JWTError("Token has been revoked")

        user_id = payload.get("sub")
        user = await self.user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise ValueError("User unavailable")

        new_access = create_jwt_token(user_id, token_type="access")
        new_refresh = refresh_token

        if settings.ROTATE_REFRESH_TOKENS:
            new_refresh = create_jwt_token(user_id, token_type="refresh")
            await _blacklist.add(payload["jti"], payload["exp"])
            
        return new_access, new_refresh

def get_blacklist_manager():
    return _blacklist