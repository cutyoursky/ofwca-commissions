"""Dopisuje do istniejacej bazy brakujace towarzystwa, osoby i aliasy z osoby.csv.

Np. po dodaniu do osoby.csv wierszy PZU (PZU;login;Imie Nazwisko;rodzaj).
Uruchomienie (z folderu backend): python -m scripts.uzupelnij_osoby
"""

import os
import sys
from pathlib import Path

import app.tables
from app.db import make_engine
from app.services.seed import seed_osoby
from dotenv import load_dotenv
from sqlalchemy.orm import Session


def main() -> None:
    load_dotenv()
    data_dir = Path(os.environ["DATA_DIR"])
    database_url = os.environ["DATABASE_URL"]

    engine = make_engine(database_url)
    with Session(engine) as session:
        try:
            dodane = seed_osoby(session, data_dir / "osoby.csv")
        except ValueError as blad:
            sys.exit(f"Przerwano, nic nie zapisano: {blad}")
        session.commit()
        print(f"Dodano aliasów: {dodane}")
    engine.dispose()


if __name__ == "__main__":
    main()
