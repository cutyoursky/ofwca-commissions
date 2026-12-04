from datetime import date
from enum import StrEnum

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Towarzystwo(Base):
    """Towarzystwo i parser jego raportów"""

    __tablename__ = "towarzystwo"

    id: Mapped[int] = mapped_column(primary_key=True)
    nazwa: Mapped[str]
    parser_key: Mapped[str]


class RodzajOfwca(StrEnum):
    """ "Kim jest osoba w rozliczeniu"""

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
    ofwca: Mapped["Ofwca"] = relationship()
    towarzystwo_id: Mapped[int] = mapped_column(ForeignKey("towarzystwo.id"))
    towarzystwo: Mapped["Towarzystwo"] = relationship()


class Produkt(Base):
    """Produkt TU"""

    __tablename__ = "produkt"
    __table_args__ = (UniqueConstraint("kod_produktu", "towarzystwo_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    kod_produktu: Mapped[str]
    towarzystwo_id: Mapped[int] = mapped_column(ForeignKey("towarzystwo.id"))
    towarzystwo: Mapped["Towarzystwo"] = relationship()


class StawkaTable(Base):
    """Stawka za dany produkt dla OFWCY"""

    __tablename__ = "stawka"

    id: Mapped[int] = mapped_column(primary_key=True)
    ofwca_id: Mapped[int] = mapped_column(ForeignKey("ofwca.id"))
    ofwca: Mapped["Ofwca"] = relationship()
    produkt_id: Mapped[int] = mapped_column(ForeignKey("produkt.id"))
    produkt: Mapped["Produkt"] = relationship()
    typ_polisy: Mapped[str | None]
    czy_ac: Mapped[bool | None]
    procent_setne: Mapped[int]
    data_od: Mapped[date]
    data_do: Mapped[date | None]
    aneks_ref: Mapped[str]

class ImportBatch(Base):

    __tablename__ = "import_batch"
    id: Mapped[int] = mapped_column(primary_key=True)
    towarzystwo_id: Mapped[int] = mapped_column(ForeignKey("towarzystwo.id"))
    towarzystwo: Mapped["Towarzystwo"] = relationship()
    okres: Mapped[date]
    plik_hash: Mapped[str] = mapped_column(unique=True)
    suma_kontrolna_grosze: Mapped[int | None]

class Transakcja(Base):
    __tablename__ = "transakcja"

    id: Mapped[int] = mapped_column(primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("import_batch.id"))
    batch: Mapped["ImportBatch"] = relationship()
    produkt_id: Mapped[int] = mapped_column(ForeignKey("produkt.id"))
    produkt: Mapped["Produkt"] = relationship()
    ofwca_id: Mapped[int] = mapped_column(ForeignKey("ofwca.id"))
    ofwca: Mapped["Ofwca"] = relationship()
    nr_polisy: Mapped[str]
    data_sprzedazy: Mapped[date | None]
    typ_polisy: Mapped[str | None]
    czy_ac: Mapped[bool]
    czy_korekta: Mapped[bool]
    podstawa_grosze: Mapped[int]
    prowizja_tu_grosze: Mapped[int]


class Zatwierdzenie(Base):
    """Zatwierdzone (zamrozone) rozliczenie miesiaca; brak wiersza = szkic."""

    __tablename__ = "zatwierdzenie"

    id: Mapped[int] = mapped_column(primary_key=True)
    okres: Mapped[date] = mapped_column(unique=True)
    data_zatwierdzenia: Mapped[date]


class ZatwierdzonaProwizja(Base):
    """Prowizja OFWCA za transakcje zapisana przy zatwierdzeniu - pozniejsza zmiana stawek jej nie zmienia."""

    __tablename__ = "zatwierdzona_prowizja"

    id: Mapped[int] = mapped_column(primary_key=True)
    zatwierdzenie_id: Mapped[int] = mapped_column(ForeignKey("zatwierdzenie.id"))
    zatwierdzenie: Mapped["Zatwierdzenie"] = relationship()
    transakcja_id: Mapped[int] = mapped_column(ForeignKey("transakcja.id"), unique=True)
    transakcja: Mapped["Transakcja"] = relationship()
    stawka_id: Mapped[int] = mapped_column(ForeignKey("stawka.id"))
    stawka: Mapped["StawkaTable"] = relationship()
    prowizja_grosze: Mapped[int]
