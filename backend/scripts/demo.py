"""Demo: API na bazie z SYNTETYCZNYCH danych z tests/fixtures (bez .env i prawdziwych danych).

Uruchomienie (z folderu backend):
    python -m scripts.demo
Potem frontend: cd frontend && npm start -> http://localhost:4200
Baza demo (demo.db w folderze backend) jest tworzona od nowa przy kazdym uruchomieniu.
"""

from pathlib import Path

import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session

from app.api.main import create_app
from app.db import make_engine
from app.services.importer import importuj_raport
from app.services.seed import seed_osoby, seed_stawki

BACKEND = Path(__file__).resolve().parents[1]
FIXTURES = BACKEND / "tests" / "fixtures"
BAZA_DEMO = BACKEND / "demo.db"


def przygotuj_baze(url: str) -> None:
    """Pusta baza (schemat z migracji) + osoby, stawki i raporty UNIQA (08/2026) i PZU (09/2026)."""
    plik = Path(url.removeprefix("sqlite:///"))
    plik.unlink(missing_ok=True)

    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")

    engine = make_engine(url)
    with Session(engine) as session:
        seed_osoby(session, FIXTURES / "osoby_sample.csv")
        seed_stawki(session, FIXTURES / "stawki_sample.csv", "UNIQA")
        seed_stawki(session, FIXTURES / "stawki_pzu_sample.csv", "PZU")
        importuj_raport(session, FIXTURES / "uniqa_panel_agenta_sample.xlsx", "UNIQA")
        importuj_raport(session, FIXTURES / "pzu_sample.xlsx", "PZU")
        session.commit()
    engine.dispose()


def main() -> None:
    url = f"sqlite:///{BAZA_DEMO.as_posix()}"
    przygotuj_baze(url)
    print(f"Baza demo: {BAZA_DEMO}")
    uvicorn.run(create_app(url), host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
