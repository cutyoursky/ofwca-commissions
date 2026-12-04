import os
import sys
from decimal import Decimal
from pathlib import Path

import app.tables
from app.db import Base, make_engine
from app.services.importer import importuj_raport
from app.tables import Transakcja
from dotenv import load_dotenv
from sqlalchemy import func, select
from sqlalchemy.orm import Session


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Użycie: python -m scripts.importuj_raport <plik_raportu.xlsx>")

    load_dotenv()
    data_dir = Path(os.environ["DATA_DIR"])
    database_url = os.environ["DATABASE_URL"]
    sciezka = data_dir / sys.argv[1]

    engine = make_engine(database_url)
    # tworzy tylko brakujace tabele (import_batch, transakcja); migracje: Alembic w kroku 8
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        try:
            batch = importuj_raport(session, sciezka, "UNIQA")
        except ValueError as blad:
            sys.exit(f"Import przerwany: {blad}")
        session.commit()

        liczba = session.scalar(
            select(func.count()).select_from(Transakcja).where(Transakcja.batch == batch)
        )
        grosze = batch.suma_kontrolna_grosze
        suma = Decimal(grosze) / 100 if grosze is not None else "brak na okładce"
        print(f"Zaimportowano {sciezka.name}")
        print(f"Okres: {batch.okres:%m/%Y}")
        print(f"Transakcji: {liczba}")
        print(f"Do Wypłaty (TU): {suma}")
    engine.dispose()


if __name__ == "__main__":
    main()
