from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.parsers.models import ParsedTransaction
from app.services.prowizja import oblicz_prowizje, wybierz_stawke
from app.services.stawki import Stawka, load_stawki_z_bazy
from app.tables import ImportBatch, Ofwca, OfwcaAlias, RodzajOfwca, Transakcja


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
        podstawa=Decimal(t.podstawa_grosze) / 100,
        prowizja_tu=Decimal(t.prowizja_tu_grosze) / 100,
    )


def sumy_per_ofwca_z_bazy(session: Session, batch: ImportBatch) -> dict[str, Decimal]:
    """Suma prowizji per OFWCA (imie_nazwisko) dla jednego importu; tylko rodzaj = ofwca."""
    stawki = load_stawki_z_bazy(session, batch.towarzystwo_id)

    # stawki sa dopasowywane po aliasie, a transakcja zna osobe:
    # bierzemy jeden alias osoby w tym TU (load_stawki_z_bazy kopiuje stawke na kazdy alias)
    alias_osoby: dict[int, str] = {}
    for a in session.scalars(
        select(OfwcaAlias)
        .where(OfwcaAlias.towarzystwo_id == batch.towarzystwo_id)
        .order_by(OfwcaAlias.alias)
    ):
        alias_osoby.setdefault(a.ofwca_id, a.alias)  # pierwszy alfabetycznie

    transakcje = session.scalars(
        select(Transakcja)
        .join(Transakcja.ofwca)
        .where(Transakcja.batch_id == batch.id, Ofwca.rodzaj == RodzajOfwca.OFWCA)
    ).all()

    wyniki: dict[str, Decimal] = {}
    for t in transakcje:
        tx = _jako_parsed(t, alias_osoby[t.ofwca_id])
        stawka = wybierz_stawke(tx, stawki)
        prowizja = oblicz_prowizje(tx.podstawa, stawka.procent)
        osoba = t.ofwca.imie_nazwisko
        wyniki[osoba] = wyniki.get(osoba, Decimal(0)) + prowizja

    return wyniki
