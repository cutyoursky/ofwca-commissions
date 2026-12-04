from datetime import date
from pathlib import Path

from app.db import make_engine
from app.tables import ImportBatch, Ofwca, Produkt, Transakcja
from sqlalchemy import select
from sqlalchemy.orm import Session

RAPORT = Path(__file__).parent / "fixtures" / "uniqa_panel_agenta_sample.xlsx"


def _importuj(api) -> dict:
    tu = next(t for t in api.get("/api/towarzystwa").json() if t["nazwa"] == "UNIQA")
    odpowiedz = api.post(
        "/api/importy",
        data={"towarzystwoId": str(tu["id"])},
        files={"plik": ("raport.xlsx", RAPORT.read_bytes())},
    )
    assert odpowiedz.status_code == 201, odpowiedz.text
    return odpowiedz.json()


def _dodaj_transakcje_bez_daty(baza_url, batch_id) -> int:
    engine = make_engine(baza_url)
    with Session(engine) as s:
        t = Transakcja(
            batch=s.get(ImportBatch, batch_id),
            produkt=s.scalars(select(Produkt).where(Produkt.kod_produktu == "CP UNIQA")).one(),
            ofwca=s.scalars(select(Ofwca).where(Ofwca.imie_nazwisko == "Jan Testowy")).one(),
            nr_polisy="900000099",
            data_sprzedazy=None,
            typ_polisy=None,
            czy_ac=False,
            czy_korekta=False,
            podstawa_grosze=100000,
            prowizja_tu_grosze=11000,
        )
        s.add(t)
        s.commit()
        id_ = t.id
    engine.dispose()
    return id_


def test_do_wyjasnienia_pusto_bez_importow(api):
    odpowiedz = api.get("/api/do-wyjasnienia")

    assert odpowiedz.status_code == 200
    assert odpowiedz.json() == []


def test_do_wyjasnienia_pusto_gdy_wszystko_ma_stawke(api):
    _importuj(api)

    assert api.get("/api/do-wyjasnienia").json() == []


def test_do_wyjasnienia_transakcja_bez_daty(api, baza_url):
    batch = _importuj(api)
    id_ = _dodaj_transakcje_bez_daty(baza_url, batch["id"])

    wynik = api.get("/api/do-wyjasnienia").json()

    assert len(wynik) == 1
    t = wynik[0]
    assert t["id"] == id_
    assert t["batchId"] == batch["id"]
    assert t["nrPolisy"] == "900000099"
    assert t["dataSprzedazy"] is None
    assert t["problemy"] == ["brak_daty"]
    assert t["stawkaId"] is None
    assert t["prowizjaOfwca"] is None
