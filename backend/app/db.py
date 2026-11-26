from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Klasa bazowa wszystkich modeli tabel"""

    pass

def make_engine(url: str) -> Engine:
    return create_engine(url)
