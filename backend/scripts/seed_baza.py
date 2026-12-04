import os
import sys
from decimal import Decimal
from pathlib import Path

import app.tables
from app.db import make_engine
from app.parsers.uniqa_panel import parse
from app.services.rozliczenie import sumy_per_ofwca
from app.services.seed import seed_osoby, seed_stawki
from app.services.stawki import load_stawki
from app.tables import Ofwca, OfwcaAlias, Produkt, StawkaTable, Towarzystwo
from dotenv import load_dotenv
from sqlalchemy import select
from sqlalchemy.orm import Session


def main() -> None:

    load_dotenv()
    data_dir = Path(os.environ["DATA_DIR"])
    database_url = os.environ["DATABASE_URL"]

    # schemat bazy zaklada Alembic: najpierw alembic upgrade head
    engine = make_engine(database_url)
    with Session(engine) as session:
        if session.scalars(select(Towarzystwo)).first() is not None:
            sys.exit("Baza nie jest pusta – usuń app.db, uruchom alembic upgrade head i seed ponownie")

        seed_osoby(session, data_dir / "osoby.csv")
        seed_stawki(session, data_dir / "stawki.csv", "UNIQA")
        session.commit()

        print("Seed zakończony:")
        for model in (Towarzystwo, Ofwca, OfwcaAlias, Produkt, StawkaTable):
            liczba = len(session.scalars(select(model)).all())
            print(f"  {model.__tablename__}: {liczba}")


if __name__ == "__main__":
    main()
