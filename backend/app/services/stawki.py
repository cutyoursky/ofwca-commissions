import csv
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import tables


@dataclass(frozen=True)
class Stawka:
    """Stawka OFWCY z aneksu"""

    ofwca_alias: str
    kod_produktu: str
    typ_polisy: str | None
    czy_ac: bool | None
    procent: Decimal
    data_od: date
    data_do: date | None
    aneks_ref: str
    # id stawki w bazie (None dla CSV); nie wchodzi do porownan - to identyfikator, nie tresc
    id: int | None = field(default=None, compare=False)


def _row_to_stawka(row) -> Stawka:
    ofwca_alias = row["ofwca_alias"]
    kod_produktu = row["kod_produktu"]
    typ_polisy = row["typ_polisy"] if row["typ_polisy"] != "" else None
    if row["czy_ac"] == "1":
        czy_ac = True
    elif row["czy_ac"] == "0":
        czy_ac = False
    else:
        czy_ac = None

    procent = Decimal(row["procent"])
    data_od = date.fromisoformat(row["data_od"])
    data_do = date.fromisoformat(row["data_do"]) if row["data_do"] != "" else None
    aneks_ref = row["aneks_ref"]

    return Stawka(
        ofwca_alias=ofwca_alias,
        kod_produktu=kod_produktu,
        typ_polisy=typ_polisy,
        czy_ac=czy_ac,
        procent=procent,
        data_od=data_od,
        data_do=data_do,
        aneks_ref=aneks_ref,
    )


def load_stawki(path: Path) -> list[Stawka]:
    with open(path, encoding="utf-8", newline="") as f:
        return [_row_to_stawka(row) for row in csv.DictReader(f, delimiter=";")]


def load_stawki_z_bazy(session: Session, towarzystwo_id: int) -> list[Stawka]:
    stawki = session.scalars(
        select(tables.StawkaTable)
        .join(tables.StawkaTable.produkt)
        .where(tables.Produkt.towarzystwo_id == towarzystwo_id)
    ).all()

    wynik = []

    for s in stawki:
        aliasy = session.scalars(
            select(tables.OfwcaAlias).where(
                tables.OfwcaAlias.ofwca_id == s.ofwca_id,
                tables.OfwcaAlias.towarzystwo_id == towarzystwo_id,
            )
        )

        for alias in aliasy:
            wynik.append(
                Stawka(
                    ofwca_alias=alias.alias,
                    kod_produktu=s.produkt.kod_produktu,
                    typ_polisy=s.typ_polisy,
                    czy_ac=s.czy_ac,
                    procent=Decimal(s.procent_setne) / 100,
                    data_od=s.data_od,
                    data_do=s.data_do,
                    aneks_ref=s.aneks_ref,
                    id=s.id,
                )
            )

    return wynik
