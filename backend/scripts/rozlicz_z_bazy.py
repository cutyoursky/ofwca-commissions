import os
import sys
from datetime import date
from decimal import Decimal

import app.tables
from app.db import make_engine
from app.services.rozliczenie import sumy_per_ofwca_z_bazy
from app.tables import ImportBatch, Towarzystwo
from dotenv import load_dotenv
from sqlalchemy import select
from sqlalchemy.orm import Session

UZYCIE = "Użycie: python -m scripts.rozlicz_z_bazy <okres RRRR-MM, np. 2026-08>"


def _okres(tekst: str) -> date:
    """'2026-08' -> 2026-08-01; zly format -> instrukcja uzycia."""
    try:
        return date.fromisoformat(f"{tekst}-01")
    except ValueError:
        sys.exit(UZYCIE)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(UZYCIE)
    okres = _okres(sys.argv[1])

    load_dotenv()
    engine = make_engine(os.environ["DATABASE_URL"])
    with Session(engine) as session:
        importy = session.scalars(
            select(ImportBatch)
            .join(ImportBatch.towarzystwo)
            .where(Towarzystwo.nazwa == "UNIQA", ImportBatch.okres == okres)
        ).all()
        if len(importy) == 0:
            sys.exit(f"Brak importu UNIQA za {okres:%m/%Y}")
        if len(importy) > 1:
            sys.exit(f"Więcej niż jeden import UNIQA za {okres:%m/%Y} ({len(importy)})")
        batch = importy[0]

        try:
            wynik = sumy_per_ofwca_z_bazy(session, batch)
        except ValueError as blad:
            sys.exit(f"Rozliczenie przerwane: {blad}")

        grosze = batch.suma_kontrolna_grosze
        suma_tu = Decimal(grosze) / 100 if grosze is not None else "brak na okładce"
        print(f"Okres: {batch.okres:%m/%Y}")
        print(f"Do Wypłaty (TU): {suma_tu}")
        for osoba, suma in sorted(wynik.items()):
            print(f"{osoba}: {suma}")
        print(f"Razem OFWCA: {sum(wynik.values(), Decimal(0))}")
    engine.dispose()


if __name__ == "__main__":
    main()
