import os
import sys
from decimal import Decimal
from pathlib import Path

from app.parsers.uniqa_panel import parse
from app.services.rozliczenie import sumy_per_ofwca
from app.services.stawki import load_stawki
from dotenv import load_dotenv


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Użycie: python -m scripts.rozlicz_lokalnie <plik_raportu.xlsx>")

    load_dotenv()
    data_dir = Path(os.environ["DATA_DIR"])
    aliasy = {a.strip() for a in os.environ["WLASCICIELKA_ALIASY"].split(";")}

    raport = parse(data_dir / sys.argv[1])
    stawki = load_stawki(data_dir / "stawki.csv")
    wynik = sumy_per_ofwca(raport.transactions, stawki, aliasy)

    print(f"Okres: {raport.summary.okres:%m/%Y}")
    print(f"Do Wypłaty (TU): {raport.summary.suma_kontrolna}")
    for alias, suma in sorted(wynik.items()):
        print(f"{alias}: {suma}")
    print(f"Razem OFWCA: {sum(wynik.values(), Decimal(0))}")


if __name__ == "__main__":
    main()
