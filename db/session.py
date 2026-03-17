from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from amanilink_gateway.core.config import settings

# Create the async engine. 
# 'echo=settings.DEBUG' will log all SQL queries when in debug mode.
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
)

# The factory for creating database sessions.
# expire_on_commit=False prevents SQLAlchemy from trying to reload 
# objects after a commit, which is safer for async workflows.
AsyncSessionLocal = async_sessionmaker(
    bind=engine, 
    class_=AsyncSession, 
    expire_on_commit=False
)

async def get_db():
    """
    Dependency to be used in FastAPI routes.
    Yields a database session and ensures it is closed after the request is finished.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()