from fastapi import Depends, HTTPException, status, Header
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from amanilink_gateway.db.session import get_db
from amanilink_gateway.utils.security import decode_token
from amanilink_gateway.repositories.user_repo import UserRepository
from amanilink_gateway.services.auth_service import get_blacklist_manager

async def get_current_user(
    authorization: Optional[str] = Header(None, alias="Authorization"), 
    db: AsyncSession = Depends(get_db)
):
    """
    Middleware-like dependency to protect routes.
    1. Validates the 'Bearer' scheme.
    2. Decodes and verifies the JWT signature.
    3. Checks the Redis blacklist for revoked JTIs.
    4. Fetches the active user from the database.
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Missing Authorization header"
        )
    
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Invalid Authorization format (Expected: Bearer <token>)"
        )

    try:
        payload = decode_token(token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Invalid or expired token"
        )

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Token type is not an access token"
        )

    # Check the blacklist manager for revoked sessions
    jti = payload.get("jti")
    blacklist = get_blacklist_manager()
    if await blacklist.is_blacklisted(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Token has been revoked/logged out"
        )

    user_id = payload.get("sub")
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="User associated with this token no longer exists"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="User account is deactivated"
        )

    return user