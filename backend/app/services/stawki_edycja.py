"""Dodawanie, zmiana i usuwanie stawek z aneksow (ekran Stawki).

Kontrole przed zapisem; blad danych -> ValueError z komunikatem po polsku.
Funkcje nie robia commit - robi go wywolujacy (API).
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.services.kwoty import na_setne
from app.services.zatwierdzanie import OkresZatwierdzony
from app.tables import Ofwca, Produkt, RodzajOfwca, StawkaTable, ZatwierdzonaProwizja

TYPY_POLISY = (None, "nowa", "wznowienie")


@dataclass(frozen=True)
class DaneStawki:
    ofwca_id: int
    produkt_id: int
    typ_polisy: str | None  # None = dowolny
    czy_ac: bool | None  # None = dowolne
    procent: Decimal  # 9 = 9%
    data_od: date
    data_do: date | None  # None = obowiazuje nadal
    aneks_ref: str


def _opis(s: StawkaTable) -> str:
    do = s.data_do.isoformat() if s.data_do else "bez końca"
    return f"{s.aneks_ref} ({s.procent_setne / 100:g}%, {s.data_od.isoformat()} – {do})"


def _nakladaja_sie(dane: DaneStawki, s: StawkaTable) -> bool:
    """Czy jakas transakcja moglaby pasowac do obu stawek (wtedy program nie wybierze)."""
    typ_wspolny = dane.typ_polisy is None or s.typ_polisy is None or dane.typ_polisy == s.typ_polisy
    ac_wspolne = dane.czy_ac is None or s.czy_ac is None or dane.czy_ac == s.czy_ac
    daty_wspolne = (dane.data_do is None or s.data_od <= dane.data_do) and (
        s.data_do is None or dane.data_od <= s.data_do
    )
    return typ_wspolny and ac_wspolne and daty_wspolne


def _sprawdz(session: Session, dane: DaneStawki, pomin_id: int | None = None) -> tuple[int, str]:
    """Kontrole danych stawki; zwraca (procent_setne, aneks_ref po obcieciu spacji)."""
    osoba = session.get(Ofwca, dane.ofwca_id)
    if osoba is None:
        raise ValueError(f"Nie ma takiej osoby (id {dane.ofwca_id})")
    if osoba.rodzaj != RodzajOfwca.OFWCA:
        raise ValueError(f"{osoba.imie_nazwisko}: stawki mają tylko osoby z rodzajem ofwca")
    if session.get(Produkt, dane.produkt_id) is None:
        raise ValueError(f"Nie ma takiego produktu (id {dane.produkt_id})")
    if dane.typ_polisy not in TYPY_POLISY:
        raise ValueError(f"Typ polisy '{dane.typ_polisy}' – dozwolone: nowa, wznowienie albo dowolny")
    if dane.procent <= 0:
        raise ValueError("Stawka musi być większa od 0%")
    if dane.procent > 100:
        raise ValueError("Stawka nie może przekraczać 100%")
    setne = na_setne(dane.procent)
    if dane.data_do is not None and dane.data_do < dane.data_od:
        raise ValueError("Data do nie może być wcześniejsza niż data od")
    aneks = dane.aneks_ref.strip()
    if not aneks:
        raise ValueError("Podaj aneks, z którego pochodzi stawka")

    inne = session.scalars(
        select(StawkaTable).where(
            StawkaTable.ofwca_id == dane.ofwca_id,
            StawkaTable.produkt_id == dane.produkt_id,
            StawkaTable.id != (pomin_id if pomin_id is not None else -1),
        )
    )
    for s in inne:
        if _nakladaja_sie(dane, s):
            raise ValueError(
                f"Stawka nakłada się na stawkę z aneksu {_opis(s)} – dwie pasujące stawki "
                "to błąd przy rozliczeniu. Zamknij starą stawkę datą do albo zmień zakres."
            )
    return setne, aneks


def dodaj_stawke(session: Session, dane: DaneStawki) -> StawkaTable:
    setne, aneks = _sprawdz(session, dane)
    stawka = StawkaTable(
        ofwca_id=dane.ofwca_id,
        produkt_id=dane.produkt_id,
        typ_polisy=dane.typ_polisy,
        czy_ac=dane.czy_ac,
        procent_setne=setne,
        data_od=dane.data_od,
        data_do=dane.data_do,
        aneks_ref=aneks,
    )
    session.add(stawka)
    session.flush()  # nadaje id; commit robi wywolujacy
    return stawka


def zmien_stawke(session: Session, stawka: StawkaTable, dane: DaneStawki) -> StawkaTable:
    setne, aneks = _sprawdz(session, dane, pomin_id=stawka.id)
    stawka.ofwca_id = dane.ofwca_id
    stawka.produkt_id = dane.produkt_id
    stawka.typ_polisy = dane.typ_polisy
    stawka.czy_ac = dane.czy_ac
    stawka.procent_setne = setne
    stawka.data_od = dane.data_od
    stawka.data_do = dane.data_do
    stawka.aneks_ref = aneks
    session.flush()
    return stawka


def usun_stawke(session: Session, stawka: StawkaTable) -> None:
    """Stawka uzyta w zatwierdzonym rozliczeniu -> OkresZatwierdzony (to historia; zamknij ja data do)."""
    uzycie = session.scalars(
        select(ZatwierdzonaProwizja).where(ZatwierdzonaProwizja.stawka_id == stawka.id)
    ).first()
    if uzycie is not None:
        raise OkresZatwierdzony(
            f"Stawka {stawka.aneks_ref} jest użyta w zatwierdzonym rozliczeniu za "
            f"{uzycie.zatwierdzenie.okres:%Y-%m} – nie można jej usunąć; "
            "zamknij ją datą do, jeśli już nie obowiązuje"
        )
    session.delete(stawka)
    session.flush()
