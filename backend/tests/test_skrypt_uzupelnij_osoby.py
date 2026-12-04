import shutil
from pathlib import Path

from app.db import make_engine
from app.tables import OfwcaAlias, Towarzystwo
from scripts import uzupelnij_osoby
from sqlalchemy import select
from sqlalchemy.orm import Session


def test_skrypt_dopisuje_nowe_aliasy_z_osoby_csv(baza_url, monkeypatch, tmp_path, capsys):
    # folder danych z osoby.csv, w ktorym jest jeden nowy alias PZU
    dane = tmp_path / "dane"
    dane.mkdir()
    osoby = shutil.copy(Path(__file__).parent / "fixtures" / "osoby_sample.csv", dane / "osoby.csv")
    with open(osoby, "a", encoding="utf-8") as f:
        f.write("PZU;PDEMO;Pracownik Demo;pracownik\n")
    monkeypatch.setenv("DATA_DIR", str(dane))

    uzupelnij_osoby.main()

    assert "Dodano aliasów: 1" in capsys.readouterr().out
    engine = make_engine(baza_url)
    with Session(engine) as s:
        alias = s.scalars(select(OfwcaAlias).where(OfwcaAlias.alias == "PDEMO")).one()
        assert alias.ofwca.imie_nazwisko == "Pracownik Demo"
        assert alias.towarzystwo.nazwa == "PZU"
        assert len(s.scalars(select(Towarzystwo)).all()) == 2
    engine.dispose()
