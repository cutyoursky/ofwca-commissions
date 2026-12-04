from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.parsers.models import ParsedTransaction
from app.services.kwoty import na_zlote
from app.services.prowizja import ProblemStawki, oblicz_prowizje, wybierz_stawke
from app.services.stawki import Stawka, load_stawki_z_bazy
from app.tables import (
    ImportBatch,
    Ofwca,
    OfwcaAlias,
    RodzajOfwca,
    Transakcja,
    ZatwierdzonaProwizja,
    Zatwierdzenie,
)


def sumy_per_ofwca(
    transactions: list[ParsedTransaction], stawki: list[Stawka], aliasy_wlascicielki: set[str]
) -> dict[str, Decimal]:
    wyniki: dict[str, Decimal] = {}
    for tx in transactions:
        if tx.ofwca_alias in aliasy_wlascicielki:
            continue

        stawka = wybierz_stawke(tx, stawki)
        prowizja = oblicz_prowizje(tx.podstawa, stawka.procent)
        wyniki[tx.ofwca_alias] = wyniki.get(tx.ofwca_alias, Decimal(0)) + prowizja

    return wyniki


def _jako_parsed(t: Transakcja, alias: str) -> ParsedTransaction:
    """Transakcja z bazy w ksztalcie, ktory rozumie wybierz_stawke."""
    return ParsedTransaction(
        nr_polisy=t.nr_polisy,
        kod_produktu=t.produkt.kod_produktu,
        ofwca_alias=alias,
        data_sprzedazy=t.data_sprzedazy,
        typ_polisy=t.typ_polisy,
        czy_korekta=t.czy_korekta,
        czy_ac=t.czy_ac,
        podstawa=na_zlote(t.podstawa_grosze),
        prowizja_tu=na_zlote(t.prowizja_tu_grosze),
    )


def _alias_osoby(session: Session, towarzystwo_id: int) -> dict[int, str]:
    """ofwca_id -> jeden alias osoby w TU.

    Stawki sa dopasowywane po aliasie, a transakcja zna osobe; load_stawki_z_bazy
    kopiuje stawke na kazdy alias, wiec wystarczy jeden (pierwszy alfabetycznie).
    """
    alias_osoby: dict[int, str] = {}
    for a in session.scalars(
        select(OfwcaAlias)
        .where(OfwcaAlias.towarzystwo_id == towarzystwo_id)
        .order_by(OfwcaAlias.alias)
    ):
        alias_osoby.setdefault(a.ofwca_id, a.alias)
    return alias_osoby


def _zamrozone(session: Session, batch: ImportBatch) -> dict[int, ZatwierdzonaProwizja] | None:
    """Okres importu zatwierdzony -> zapisane prowizje (transakcja_id -> zapis); szkic -> None."""
    zatwierdzony = session.scalars(
        select(Zatwierdzenie.id).where(Zatwierdzenie.okres == batch.okres)
    ).first()
    if zatwierdzony is None:
        return None
    return {
        z.transakcja_id: z
        for z in session.scalars(
            select(ZatwierdzonaProwizja)
            .join(ZatwierdzonaProwizja.transakcja)
            .where(Transakcja.batch_id == batch.id)
        )
    }


def prowizje_importu(
    session: Session, batch: ImportBatch
) -> list[tuple[Transakcja, Decimal]]:
    """Prowizja OFWCA dla kazdej transakcji importu; tylko osoby z rodzaj = ofwca.

    Brak stawki, brak daty albo dwie pasujace stawki -> ValueError (z wybierz_stawke).
    Okres zatwierdzony -> prowizje zapisane przy zatwierdzeniu (stawki nie sa czytane).
    """
    zamrozone = _zamrozone(session, batch)
    if zamrozone is not None:
        return [
            (z.transakcja, na_zlote(z.prowizja_grosze))
            for z in sorted(zamrozone.values(), key=lambda z: z.transakcja_id)
        ]

    stawki = load_stawki_z_bazy(session, batch.towarzystwo_id)
    alias_osoby = _alias_osoby(session, batch.towarzystwo_id)

    transakcje = session.scalars(
        select(Transakcja)
        .join(Transakcja.ofwca)
        .where(Transakcja.batch_id == batch.id, Ofwca.rodzaj == RodzajOfwca.OFWCA)
    ).all()

    wynik = []
    for t in transakcje:
        tx = _jako_parsed(t, alias_osoby[t.ofwca_id])
        stawka = wybierz_stawke(tx, stawki)
        wynik.append((t, oblicz_prowizje(tx.podstawa, stawka.procent)))
    return wynik


def sumy_per_ofwca_z_bazy(session: Session, batch: ImportBatch) -> dict[str, Decimal]:
    """Suma prowizji per OFWCA (imie_nazwisko) dla jednego importu; tylko rodzaj = ofwca."""
    wyniki: dict[str, Decimal] = {}
    for t, prowizja in prowizje_importu(session, batch):
        osoba = t.ofwca.imie_nazwisko
        wyniki[osoba] = wyniki.get(osoba, Decimal(0)) + prowizja
    return wyniki


@dataclass(frozen=True)
class OcenaTransakcji:
    """Wynik przypisania stawki do jednej transakcji (ekran Do wyjasnienia).

    Dla rodzaj != ofwca (wlascicielka, pracownik): brak stawki, prowizji i problemow.
    """

    transakcja: Transakcja
    stawka_id: int | None
    prowizja: Decimal | None
    problemy: tuple[str, ...]


def ocen_import(session: Session, batch: ImportBatch) -> list[OcenaTransakcji]:
    """Ocena kazdej transakcji importu; problem ze stawka nie przerywa, tylko trafia do wyniku.

    Okres zatwierdzony -> stawka i prowizja zapisane przy zatwierdzeniu, bez problemow.
    """
    transakcje = session.scalars(
        select(Transakcja).where(Transakcja.batch_id == batch.id).order_by(Transakcja.id)
    )
    zamrozone = _zamrozone(session, batch)
    if zamrozone is not None:
        wynik = []
        for t in transakcje:
            z = zamrozone.get(t.id)
            if z is None:  # osoba spoza OFWCA
                wynik.append(OcenaTransakcji(t, None, None, ()))
            else:
                wynik.append(OcenaTransakcji(t, z.stawka_id, na_zlote(z.prowizja_grosze), ()))
        return wynik

    stawki = load_stawki_z_bazy(session, batch.towarzystwo_id)
    alias_osoby = _alias_osoby(session, batch.towarzystwo_id)

    wynik = []
    for t in transakcje:
        if t.ofwca.rodzaj != RodzajOfwca.OFWCA:
            wynik.append(OcenaTransakcji(t, None, None, ()))
            continue
        tx = _jako_parsed(t, alias_osoby[t.ofwca_id])
        try:
            stawka = wybierz_stawke(tx, stawki)
        except ProblemStawki as problem:
            wynik.append(OcenaTransakcji(t, None, None, (problem.problem,)))
            continue
        wynik.append(
            OcenaTransakcji(t, stawka.id, oblicz_prowizje(tx.podstawa, stawka.procent), ())
        )
    return wynik


def do_wyjasnienia(session: Session) -> list[OcenaTransakcji]:
    """Transakcje z problemem ze wszystkich importow; najnowszy okres pierwszy."""
    importy = session.scalars(
        select(ImportBatch).order_by(ImportBatch.okres.desc(), ImportBatch.id.desc())
    )
    return [o for batch in importy for o in ocen_import(session, batch) if o.problemy]
