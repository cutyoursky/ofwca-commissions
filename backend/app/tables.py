from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from enum import StrEnum

class Towarzystwo(Base):
    """Towarzystwo i parser jego raportów"""

    __tablename__ = "towarzystwo"

    id: Mapped[int] = mapped_column(primary_key=True)
    nazwa: Mapped[str]
    parser_key: Mapped[str]

class RodzajOfwca(StrEnum):
    """"Kim jest osoba w rozliczeniu"""
    OFWCA = "ofwca"
    WLASCICIELKA = "wlascicielka"
    PRACOWNIK = "pracownik"

class Ofwca(Base):
    """OFWCA lub właścicielka"""

    __tablename__ = "ofwca"

    id: Mapped[int] = mapped_column(primary_key=True)
    imie_nazwisko: Mapped[str]
    aktywny: Mapped[bool] = mapped_column(default=True)
    rodzaj: Mapped[RodzajOfwca] = mapped_column(default=RodzajOfwca.OFWCA)

class OfwcaAlias(Base):
    """Alias sprzedawcy w danym TU"""

    __tablename__ = "ofwca_alias"
    __table_args__ = (UniqueConstraint("alias", "towarzystwo_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    alias: Mapped[str]
    ofwca_id: Mapped[int] = mapped_column(ForeignKey("ofwca.id"))
    towarzystwo_id: Mapped[int] = mapped_column(ForeignKey("towarzystwo.id"))

class Produkt(Base):
    """Produkt TU"""

    __tablename__ = "produkt"
    __table_args__ = (UniqueConstraint("kod_produktu", "towarzystwo_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    kod_produktu: Mapped[str]
    towarzystwo_id: Mapped[int] = mapped_column(ForeignKey("towarzystwo.id"))
