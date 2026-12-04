"""Krok 7: rozliczenie tego samego raportu liczone z CSV (stary sposob) i z bazy musi byc rowne."""

import os
import sys
from pathlib import Path

import app.tables
from app.db import make_engine
from app.parsers.uniqa_panel import parse
from app.services.importer import hash_pliku
from app.services.porownanie import roznice, sumy_per_osoba
from app.services.rozliczenie import sumy_per_ofwca, sumy_per_ofwca_z_bazy
from app.services.stawki import load_stawki
from app.tables import ImportBatch, OfwcaAlias
from dotenv import load_dotenv
from sqlalchemy import select
from sqlalchemy.orm import Session


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Użycie: python -m scripts.porownaj_baza_csv <plik_raportu.xlsx>")

    load_dotenv()
    data_dir = Path(os.environ["DATA_DIR"])
    sciezka = data_dir / sys.argv[1]

    engine = make_engine(os.environ["DATABASE_URL"])
    with Session(engine) as session:
        batch = session.scalars(
            select(ImportBatch).where(ImportBatch.plik_hash == hash_pliku(sciezka))
        ).one_or_none()
        if batch is None:
            sys.exit(
                f"Plik {sciezka.name} nie był importowany – "
                "uruchom najpierw scripts.importuj_raport"
            )

        # stary sposob: raport + stawki.csv, wlascicielka wg WLASCICIELKA_ALIASY
        aliasy_wlascicielki = {a.strip() for a in os.environ["WLASCICIELKA_ALIASY"].split(";")}
        raport = parse(sciezka)
        stawki_csv = load_stawki(data_dir / "stawki.csv")
        z_csv_per_alias = sumy_per_ofwca(raport.transactions, stawki_csv, aliasy_wlascicielki)

        osoba_aliasu = {
            a.alias: a.ofwca.imie_nazwisko
            for a in session.scalars(
                select(OfwcaAlias).where(OfwcaAlias.towarzystwo_id == batch.towarzystwo_id)
            )
        }
        z_csv = sumy_per_osoba(z_csv_per_alias, osoba_aliasu)

        # nowy sposob: wszystko z bazy
        z_bazy = sumy_per_ofwca_z_bazy(session, batch)

        lista_roznic = roznice(z_csv, z_bazy)
        osoby_z_roznica = {r.osoba for r in lista_roznic}

        print(f"Porównanie {batch.okres:%m/%Y}: CSV vs baza")
        for osoba in sorted(z_csv.keys() | z_bazy.keys()):
            linia = f"{osoba}: CSV {z_csv.get(osoba, '-')} | baza {z_bazy.get(osoba, '-')}"
            if osoba in osoby_z_roznica:
                linia += "  <-- RÓŻNICA"
            print(linia)
    engine.dispose()

    if lista_roznic:
        sys.exit(f"WYNIK: różnice: {len(lista_roznic)}")
    print("WYNIK: zgodne")


if __name__ == "__main__":
    main()
