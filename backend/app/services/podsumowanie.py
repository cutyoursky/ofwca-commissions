"""Podsumowanie miesiaca: noty OFWCA i marza wlascicielki ze wszystkich importow za okres."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.services.kwoty import na_zlote
from app.services.rozliczenie import prowizje_importu
from app.tables import ImportBatch, Transakcja


@dataclass
class PozycjaRozliczenia:
    """Jedna nota prowizyjna: OFWCA w danym okresie."""

    ofwca_id: int
    ofwca_nazwa: str
    liczba_transakcji: int = 0
    suma_podstawy: Decimal = Decimal("0.00")
    kwota: Decimal = Decimal("0.00")


@dataclass
class PodsumowanieOkresu:
    okres: date
    prowizja_tu: Decimal
    rozliczenia: list[PozycjaRozliczenia] = field(default_factory=list)

    @property
    def wyplaty_ofwca(self) -> Decimal:
        return sum((r.kwota for r in self.rozliczenia), Decimal("0.00"))

    @property
    def marza(self) -> Decimal:
        return self.prowizja_tu - self.wyplaty_ofwca


def podsumowanie_okresu(session: Session, okres: date) -> PodsumowanieOkresu | None:
    """Wszystkie importy za okres (kazde TU ze swoimi stawkami); None = brak importow.

    Brak stawki / daty / dwie stawki -> ValueError (rozliczenie nie zgaduje).
    """
    importy = session.scalars(select(ImportBatch).where(ImportBatch.okres == okres)).all()
    if not importy:
        return None

    # prowizja TU: wszystkie transakcje, takze wlascicielki i pracownika
    prowizja_tu_grosze = session.scalar(
        select(func.sum(Transakcja.prowizja_tu_grosze)).where(
            Transakcja.batch_id.in_([b.id for b in importy])
        )
    )

    pozycje: dict[int, PozycjaRozliczenia] = {}
    for batch in importy:
        for t, prowizja in prowizje_importu(session, batch):
            p = pozycje.setdefault(
                t.ofwca_id, PozycjaRozliczenia(t.ofwca_id, t.ofwca.imie_nazwisko)
            )
            p.liczba_transakcji += 1
            p.suma_podstawy += na_zlote(t.podstawa_grosze)
            p.kwota += prowizja

    return PodsumowanieOkresu(
        okres=okres,
        prowizja_tu=na_zlote(prowizja_tu_grosze or 0),
        rozliczenia=sorted(pozycje.values(), key=lambda p: p.ofwca_nazwa),
    )
