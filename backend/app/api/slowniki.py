"""Slowniki: towarzystwa, produkty, osoby z aliasami (odczyt); stawki (odczyt i edycja)."""

from decimal import Decimal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.api.deps import SessionDep
from app.api.schemas import (
    OfwcaAliasOut,
    OfwcaOut,
    ProduktOut,
    StawkaOut,
    StawkaZapisIn,
    TowarzystwoOut,
)
from app.services.stawki_edycja import DaneStawki, dodaj_stawke, usun_stawke, zmien_stawke
from app.tables import Ofwca, OfwcaAlias, Produkt, StawkaTable, Towarzystwo

router = APIRouter(prefix="/api")


@router.get("/towarzystwa")
def lista_towarzystw(session: SessionDep) -> list[TowarzystwoOut]:
    towarzystwa = session.scalars(select(Towarzystwo).order_by(Towarzystwo.nazwa))
    return [TowarzystwoOut.model_validate(t) for t in towarzystwa]


@router.get("/produkty")
def lista_produktow(
    session: SessionDep, towarzystwo_id: int | None = Query(None, alias="towarzystwoId")
) -> list[ProduktOut]:
    zapytanie = select(Produkt).order_by(Produkt.kod_produktu)
    if towarzystwo_id is not None:
        zapytanie = zapytanie.where(Produkt.towarzystwo_id == towarzystwo_id)
    return [ProduktOut.model_validate(p) for p in session.scalars(zapytanie)]


@router.get("/ofwca")
def lista_ofwca(session: SessionDep) -> list[OfwcaOut]:
    # Ofwca nie ma relacji do aliasow, wiec grupujemy je recznie: jedno zapytanie
    aliasy: dict[int, list[OfwcaAliasOut]] = {}
    for a in session.scalars(select(OfwcaAlias).order_by(OfwcaAlias.alias)):
        aliasy.setdefault(a.ofwca_id, []).append(OfwcaAliasOut.model_validate(a))

    return [
        OfwcaOut(
            id=o.id,
            imie_nazwisko=o.imie_nazwisko,
            aktywny=o.aktywny,
            rodzaj=o.rodzaj,
            aliasy=aliasy.get(o.id, []),
        )
        for o in session.scalars(select(Ofwca).order_by(Ofwca.imie_nazwisko))
    ]


@router.get("/stawki")
def lista_stawek(
    session: SessionDep,
    ofwca_id: int | None = Query(None, alias="ofwcaId"),
    produkt_id: int | None = Query(None, alias="produktId"),
) -> list[StawkaOut]:
    zapytanie = select(StawkaTable).order_by(StawkaTable.id)
    if ofwca_id is not None:
        zapytanie = zapytanie.where(StawkaTable.ofwca_id == ofwca_id)
    if produkt_id is not None:
        zapytanie = zapytanie.where(StawkaTable.produkt_id == produkt_id)

    return [stawka_out(s) for s in session.scalars(zapytanie)]


def stawka_out(s: StawkaTable) -> StawkaOut:
    return StawkaOut(
        id=s.id,
        ofwca_id=s.ofwca_id,
        produkt_id=s.produkt_id,
        typ_polisy=s.typ_polisy,
        czy_ac=s.czy_ac,
        procent=Decimal(s.procent_setne) / 100,  # 900 -> 9 (%)
        data_od=s.data_od,
        data_do=s.data_do,
        aneks_ref=s.aneks_ref,
    )


def _dane(body: StawkaZapisIn) -> DaneStawki:
    return DaneStawki(**body.model_dump())


def _stawka_albo_404(session: SessionDep, stawka_id: int) -> StawkaTable:
    stawka = session.get(StawkaTable, stawka_id)
    if stawka is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie ma takiej stawki")
    return stawka


@router.post("/stawki", status_code=status.HTTP_201_CREATED)
def nowa_stawka(session: SessionDep, body: StawkaZapisIn) -> StawkaOut:
    try:
        stawka = dodaj_stawke(session, _dane(body))
    except ValueError as blad:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(blad)) from blad
    session.commit()
    return stawka_out(stawka)


@router.put("/stawki/{stawka_id}")
def zmiana_stawki(session: SessionDep, stawka_id: int, body: StawkaZapisIn) -> StawkaOut:
    stawka = _stawka_albo_404(session, stawka_id)
    try:
        zmien_stawke(session, stawka, _dane(body))
    except ValueError as blad:
        session.rollback()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(blad)) from blad
    session.commit()
    return stawka_out(stawka)


@router.delete("/stawki/{stawka_id}", status_code=status.HTTP_204_NO_CONTENT)
def usuniecie_stawki(session: SessionDep, stawka_id: int) -> None:
    usun_stawke(session, _stawka_albo_404(session, stawka_id))
    session.commit()
