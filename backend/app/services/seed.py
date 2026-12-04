import csv
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.services.kwoty import na_setne
from app.services.stawki import load_stawki
from app.tables import Ofwca, OfwcaAlias, Produkt, RodzajOfwca, StawkaTable, Towarzystwo

PARSER_KEYS = {"UNIQA": "uniqa_panel", "PZU": "pzu"}


def seed_osoby(session: Session, path: Path) -> int:
    """Towarzystwa, osoby i aliasy z osoby.csv; zwraca liczbe dodanych aliasow.

    Na bazie z danymi dopisuje tylko brakujace (np. aliasy nowego TU): istniejace TU
    (po nazwie), osoby (po imieniu i nazwisku) i aliasy zostaja bez zmian.
    Alias juz przypisany innej osobie -> ValueError.
    """
    towarzystwa = {t.nazwa: t for t in session.scalars(select(Towarzystwo))}
    osoby = {o.imie_nazwisko: o for o in session.scalars(select(Ofwca))}
    aliasy = {(a.towarzystwo.nazwa, a.alias): a for a in session.scalars(select(OfwcaAlias))}
    dodane = 0

    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter=";"):
            nazwa_tu = row["towarzystwo"].strip()
            if nazwa_tu not in towarzystwa:
                if nazwa_tu not in PARSER_KEYS:
                    raise ValueError(f"Nieznane towarzystwo: {nazwa_tu}")
                towarzystwa[nazwa_tu] = Towarzystwo(
                    nazwa=nazwa_tu, parser_key=PARSER_KEYS[nazwa_tu]
                )

            imie = row["imie_nazwisko"].strip()
            if imie not in osoby:
                osoby[imie] = Ofwca(
                    imie_nazwisko=imie, rodzaj=RodzajOfwca(row["rodzaj"].strip())
                )

            alias = row["alias"].strip()
            istniejacy = aliasy.get((nazwa_tu, alias))
            if istniejacy is not None:
                if istniejacy.ofwca is not osoby[imie]:
                    raise ValueError(
                        f"Alias {alias} ({nazwa_tu}) należy już do "
                        f"{istniejacy.ofwca.imie_nazwisko}, nie do {imie}"
                    )
                continue

            aliasy[(nazwa_tu, alias)] = OfwcaAlias(
                alias=alias, ofwca=osoby[imie], towarzystwo=towarzystwa[nazwa_tu]
            )
            session.add(aliasy[(nazwa_tu, alias)])
            dodane += 1

    return dodane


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

        try:
            setne = na_setne(s.procent)
        except ValueError as blad:
            raise ValueError(f"{blad} (OFWCA {s.ofwca_alias})") from blad

        session.add(
            StawkaTable(
                ofwca=alias.ofwca,
                produkt=produkty[kod],
                typ_polisy=s.typ_polisy,
                czy_ac=s.czy_ac,
                procent_setne=setne,
                data_od=s.data_od,
                data_do=s.data_do,
                aneks_ref=s.aneks_ref,
            )
        )
