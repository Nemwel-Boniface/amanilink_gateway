from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    """
    The unified base class for all SQLAlchemy models.
    All models will inherit from this to stay registered with the metadata.
    """
    pass