import csv
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.services.stawki import load_stawki
from app.tables import Ofwca, OfwcaAlias, Produkt, RodzajOfwca, StawkaTable, Towarzystwo

PARSER_KEYS = {"UNIQA": "uniqa_panel"}


def seed_osoby(session: Session, path: Path):

    towarzystwa: dict[str, Towarzystwo] = {}
    osoby: dict[str, Ofwca] = {}

    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter=";"):
            nazwa_tu = row["towarzystwo"].strip()
            if nazwa_tu not in towarzystwa:
                towarzystwa[nazwa_tu] = Towarzystwo(
                    nazwa=nazwa_tu, parser_key=PARSER_KEYS[nazwa_tu]
                )

            imie = row["imie_nazwisko"].strip()
            if imie not in osoby:
                osoby[imie] = Ofwca(
                    imie_nazwisko=imie, rodzaj=RodzajOfwca(row["rodzaj"].strip())
                )

            session.add(
                OfwcaAlias(
                    alias=row["alias"].strip(),
                    ofwca=osoby[imie],
                    towarzystwo=towarzystwa[nazwa_tu],
                )
            )


def seed_stawki(session: Session, path: Path, nazwa_tu: str):
    tu = session.scalars(select(Towarzystwo).where(Towarzystwo.nazwa == nazwa_tu)).one()
    produkty: dict[str, Produkt] = {}

    for s in load_stawki(path):
        alias = session.scalars(
            select(OfwcaAlias).where(
                OfwcaAlias.alias == s.ofwca_alias, OfwcaAlias.towarzystwo_id == tu.id
            )
        ).one()

        kod = s.kod_produktu
        if kod not in produkty:
            produkty[kod] = Produkt(kod_produktu=kod, towarzystwo=tu)

        setne = s.procent * 100
        if setne != setne.to_integral_value():
            raise ValueError(
                f"Stawka {s.procent}% dla {s.ofwca_alias} ma więcej niż 2 miejsca po przecinku"
            )

        session.add(
            StawkaTable(
                ofwca=alias.ofwca,
                produkt=produkty[kod],
                typ_polisy=s.typ_polisy,
                czy_ac=s.czy_ac,
                procent_setne=int(setne),
                data_od=s.data_od,
                data_do=s.data_do,
                aneks_ref=s.aneks_ref,
            )
        )
