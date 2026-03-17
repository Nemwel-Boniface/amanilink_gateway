from passlib.context import CryptContext
from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone
import uuid

from amanilink_gateway.core.config import settings

# Argon2id is the gold standard for HealthTech security in 2026
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

def hash_password(password: str) -> str:
    """Hash a plain text password using Argon2id."""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain text password against a hash."""
    return pwd_context.verify(plain_password, hashed_password)

def create_jwt_token(subject: str, token_type: str = "access", expires_delta: timedelta | None = None) -> str:
    """
    Create a JWT. 
    Includes a 'jti' (JWT ID) to enable precise blacklisting in our Redis store.
    """
    now = datetime.now(timezone.utc)
    
    if expires_delta is None:
        if token_type == "access":
            expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        else:
            expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    expire = now + expires_delta
    # A unique identifier for THIS specific token instance
    jti = str(uuid.uuid4())
    
    payload = {
        "sub": str(subject),    # User ID
        "type": token_type,     # access vs refresh
        "exp": int(expire.timestamp()),
        "iat": int(now.timestamp()),
        "jti": jti,
    }
    
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def decode_token(token: str) -> dict:
    """
    Validate the token signature and return the payload.
    Raises JWTError if the token is forged or expired.
    """
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        raise

def token_expires_in_seconds_from_payload(payload: dict) -> int:
    """
    Calculate the TTL for Redis. 
    We blacklist tokens for their remaining lifetime only to save memory.
    """
    now_ts = int(datetime.now(timezone.utc).timestamp())
    exp = int(payload.get("exp", now_ts))
    return max(0, exp - now_ts)