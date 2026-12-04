"""Zatwierdzanie (zamrazanie) rozliczenia miesiaca.

Zatwierdzenie zapisuje prowizje kazdej transakcji OFWCA; od tej chwili okres liczy sie
z zapisanych kwot, a importow za okres nie mozna dodawac ani usuwac.
Funkcje nie robia commit - robi go wywolujacy (API).
"""

from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.services.kwoty import na_grosze
from app.services.rozliczenie import ocen_import
from app.tables import ImportBatch, ZatwierdzonaProwizja, Zatwierdzenie


class OkresZatwierdzony(Exception):
    """Zmiana, ktorej nie wolno zrobic w zatwierdzonym okresie (API: 409)."""


def _transakcje(n: int) -> str:
    """1 transakcja, 2-4 transakcje (bez 12-14), pozostale: transakcji."""
    if n == 1:
        return "1 transakcja"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} transakcje"
    return f"{n} transakcji"


def zatwierdzenie_okresu(session: Session, okres: date) -> Zatwierdzenie | None:
    return session.scalars(select(Zatwierdzenie).where(Zatwierdzenie.okres == okres)).first()


def sprawdz_otwarty(session: Session, okres: date) -> None:
    """Okres zatwierdzony -> OkresZatwierdzony (przed kazda zmiana importow za okres)."""
    z = zatwierdzenie_okresu(session, okres)
    if z is not None:
        raise OkresZatwierdzony(
            f"Rozliczenie za {okres:%Y-%m} jest zatwierdzone ({z.data_zatwierdzenia}) – "
            "najpierw cofnij zatwierdzenie"
        )


def zatwierdz(session: Session, okres: date, dzis: date) -> Zatwierdzenie:
    """Zamraza rozliczenie okresu.

    Juz zatwierdzony -> OkresZatwierdzony; brak importow -> LookupError;
    transakcje do wyjasnienia -> ValueError (nic nie jest zapisane).
    """
    sprawdz_otwarty(session, okres)
    importy = session.scalars(select(ImportBatch).where(ImportBatch.okres == okres)).all()
    if not importy:
        raise LookupError(f"Brak importów za {okres:%Y-%m}")

    oceny = [o for batch in importy for o in ocen_import(session, batch)]
    problemy = [o for o in oceny if o.problemy]
    if problemy:
        raise ValueError(
            f"Nie można zatwierdzić rozliczenia za {okres:%Y-%m}: "
            f"{_transakcje(len(problemy))} do wyjaśnienia"
        )

    zatwierdzenie = Zatwierdzenie(okres=okres, data_zatwierdzenia=dzis)
    session.add(zatwierdzenie)
    for o in oceny:
        if o.stawka_id is None:  # osoba spoza OFWCA - bez prowizji
            continue
        session.add(
            ZatwierdzonaProwizja(
                zatwierdzenie=zatwierdzenie,
                transakcja_id=o.transakcja.id,
                stawka_id=o.stawka_id,
                prowizja_grosze=na_grosze(o.prowizja),
            )
        )
    session.flush()
    return zatwierdzenie


def cofnij_zatwierdzenie(session: Session, okres: date) -> None:
    """Okres znow jest szkicem (liczonym na biezaco); niezatwierdzony -> LookupError."""
    z = zatwierdzenie_okresu(session, okres)
    if z is None:
        raise LookupError(f"Rozliczenie za {okres:%Y-%m} nie jest zatwierdzone")
    session.execute(delete(ZatwierdzonaProwizja).where(ZatwierdzonaProwizja.zatwierdzenie_id == z.id))
    session.delete(z)
    session.flush()
