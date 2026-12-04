from pathlib import Path

import pytest
from app.db import make_engine
from app.tables import Towarzystwo
from sqlalchemy.orm import Session

RAPORT = Path(__file__).parent / "fixtures" / "uniqa_panel_agenta_sample.xlsx"


def _id_tu(api, nazwa="UNIQA") -> int:
    return next(t["id"] for t in api.get("/api/towarzystwa").json() if t["nazwa"] == nazwa)


def _wyslij(api, towarzystwo_id, tresc=None, nazwa="raport.xlsx"):
    tresc = RAPORT.read_bytes() if tresc is None else tresc
    return api.post(
        "/api/importy",
        data={"towarzystwoId": str(towarzystwo_id)},
        files={"plik": (nazwa, tresc)},
    )


def _dodaj_tu(baza_url, nazwa, parser_key) -> None:
    engine = make_engine(baza_url)
    with Session(engine) as s:
        s.add(Towarzystwo(nazwa=nazwa, parser_key=parser_key))
        s.commit()
    engine.dispose()


@pytest.fixture
def zaimportowany(api):
    odpowiedz = _wyslij(api, _id_tu(api))
    assert odpowiedz.status_code == 201, odpowiedz.text
    return odpowiedz.json()


# ---------- POST /api/importy ----------


def test_import_201_okladka(api, zaimportowany):
    assert zaimportowany["towarzystwoId"] == _id_tu(api)
    assert zaimportowany["okres"] == "2026-08"
    assert len(zaimportowany["plikHash"]) == 64
    assert isinstance(zaimportowany["id"], int)


def test_import_201_sumy(zaimportowany):
    assert zaimportowany["liczbaTransakcji"] == 7
    # 1000 + 1800 + 5.53 + 810 - 200 + 500 + 1500
    assert zaimportowany["sumaPodstawy"] == 5415.53
    assert zaimportowany["sumaProwizjiTu"] == 809.25
    assert zaimportowany["sumaKontrolnaRaportu"] == 809.25


def test_import_ten_sam_plik_409(api, zaimportowany):
    odpowiedz = _wyslij(api, _id_tu(api))

    assert odpowiedz.status_code == 409
    assert "zaimportowany" in odpowiedz.json()["detail"]
    assert len(api.get("/api/importy").json()) == 1


def test_import_ten_sam_plik_409_nazwa_wgranego_pliku(api, zaimportowany):
    """Komunikat podaje nazwe pliku od uzytkownika, nie nazwe pliku tymczasowego."""
    odpowiedz = _wyslij(api, _id_tu(api), nazwa="sierpien.xlsx")

    assert odpowiedz.json()["detail"] == "Plik sierpien.xlsx był już zaimportowany"


def test_import_nieznane_aliasy_422_nic_nie_zapisane(api, baza_url):
    # nowe TU bez zadnych aliasow: wszystkie osoby z raportu sa nieznane
    _dodaj_tu(baza_url, "UNIQA TEST", "uniqa_panel")
    produkty_przed = api.get("/api/produkty").json()

    odpowiedz = _wyslij(api, _id_tu(api, "UNIQA TEST"))

    assert odpowiedz.status_code == 422
    assert "Nieznane aliasy" in odpowiedz.json()["detail"]
    assert "Jan Testowy" in odpowiedz.json()["detail"]
    assert api.get("/api/importy").json() == []
    assert api.get("/api/produkty").json() == produkty_przed


def test_import_tu_bez_parsera_422(api, baza_url):
    _dodaj_tu(baza_url, "HESTIA", "hestia")

    odpowiedz = _wyslij(api, _id_tu(api, "HESTIA"))

    assert odpowiedz.status_code == 422
    assert "parsera" in odpowiedz.json()["detail"]


def test_import_pzu_201(api):
    tresc = (Path(__file__).parent / "fixtures" / "pzu_sample.xlsx").read_bytes()

    odpowiedz = _wyslij(api, _id_tu(api, "PZU"), tresc=tresc, nazwa="pzu_wrzesien.xlsx")

    assert odpowiedz.status_code == 201, odpowiedz.text
    batch = odpowiedz.json()
    assert batch["towarzystwoId"] == _id_tu(api, "PZU")
    assert batch["okres"] == "2026-09"
    assert batch["liczbaTransakcji"] == 6
    assert batch["sumaPodstawy"] == 9530.5
    assert batch["sumaProwizjiTu"] == 504.66
    assert batch["sumaKontrolnaRaportu"] == 504.66


def test_import_raportu_uniqa_jako_pzu_422(api):
    odpowiedz = _wyslij(api, _id_tu(api, "PZU"))

    assert odpowiedz.status_code == 422
    assert "PZU" in odpowiedz.json()["detail"]
    assert api.get("/api/importy").json() == []


def test_import_nieznane_towarzystwo_404(api):
    odpowiedz = _wyslij(api, 999)

    assert odpowiedz.status_code == 404
    assert "towarzystwa" in odpowiedz.json()["detail"]


def test_import_plik_nie_excel_422(api):
    odpowiedz = _wyslij(api, _id_tu(api), tresc=b"to nie jest excel", nazwa="x.xlsx")

    assert odpowiedz.status_code == 422
    assert "Nie udało się zaimportować" in odpowiedz.json()["detail"]
    assert api.get("/api/importy").json() == []


def test_import_bez_pliku_422(api):
    odpowiedz = api.post("/api/importy", data={"towarzystwoId": str(_id_tu(api))})
    assert odpowiedz.status_code == 422


# ---------- GET /api/importy ----------


def test_lista_importow_jak_odpowiedz_post(api, zaimportowany):
    assert api.get("/api/importy").json() == [zaimportowany]


def test_lista_importow_pusta(api):
    assert api.get("/api/importy").json() == []


# ---------- GET /api/importy/{id}/transakcje ----------


def test_transakcje_importu_7(api, zaimportowany):
    transakcje = api.get(f"/api/importy/{zaimportowany['id']}/transakcje").json()

    assert len(transakcje) == 7
    assert all(t["batchId"] == zaimportowany["id"] for t in transakcje)


def test_transakcje_korekta_pola(api, zaimportowany):
    transakcje = api.get(f"/api/importy/{zaimportowany['id']}/transakcje").json()
    jan = next(o for o in api.get("/api/ofwca").json() if o["imieNazwisko"] == "Jan Testowy")
    cp = next(p for p in api.get("/api/produkty").json() if p["kodProduktu"] == "CP UNIQA")

    korekty = [t for t in transakcje if t["czyKorekta"]]
    assert len(korekty) == 1
    k = korekty[0]
    assert k["podstawa"] == -200
    assert k["ofwcaId"] == jan["id"]
    assert k["produktId"] == cp["id"]
    assert k["czyAc"] is False
    assert k["dataSprzedazy"] == "2026-08-20"
    assert isinstance(k["nrPolisy"], str)
    assert set(k) == {
        "id", "batchId", "nrPolisy", "produktId", "ofwcaId", "dataSprzedazy",
        "typPolisy", "czyAc", "czyKorekta", "podstawa", "prowizjaTu",
        "stawkaId", "prowizjaOfwca", "problemy",
    }


def test_transakcje_wynik_stawki_korekty(api, zaimportowany):
    transakcje = api.get(f"/api/importy/{zaimportowany['id']}/transakcje").json()
    stawki_jana = {s["id"]: s for s in api.get("/api/stawki").json()}

    k = next(t for t in transakcje if t["czyKorekta"])
    assert k["prowizjaOfwca"] == -18.0  # -200 x 9%
    assert stawki_jana[k["stawkaId"]]["procent"] == 9
    assert k["problemy"] == []


def test_transakcje_suma_prowizji_ofwca_jana_369(api, zaimportowany):
    transakcje = api.get(f"/api/importy/{zaimportowany['id']}/transakcje").json()
    jan = next(o for o in api.get("/api/ofwca").json() if o["imieNazwisko"] == "Jan Testowy")

    assert sum(t["prowizjaOfwca"] for t in transakcje if t["ofwcaId"] == jan["id"]) == 369.0


def test_transakcje_wlascicielki_bez_wyniku_stawki(api, zaimportowany):
    transakcje = api.get(f"/api/importy/{zaimportowany['id']}/transakcje").json()
    osoby = {o["id"]: o for o in api.get("/api/ofwca").json()}

    nie_ofwca = [t for t in transakcje if osoby[t["ofwcaId"]]["rodzaj"] != "ofwca"]
    assert len(nie_ofwca) == 1
    assert nie_ofwca[0]["stawkaId"] is None
    assert nie_ofwca[0]["prowizjaOfwca"] is None
    assert nie_ofwca[0]["problemy"] == []


def test_transakcje_nieznany_import_404(api):
    odpowiedz = api.get("/api/importy/999/transakcje")

    assert odpowiedz.status_code == 404
    assert "importu" in odpowiedz.json()["detail"]


@pytest.fixture
def drugi_import(api, baza_url, zaimportowany):
    """Drugi import (wrzesien) z jedna transakcja Jana, dodany wprost do bazy."""
    from datetime import date

    from app.tables import ImportBatch, Ofwca, Produkt, Transakcja
    from sqlalchemy import select

    engine = make_engine(baza_url)
    with Session(engine) as s:
        batch = ImportBatch(
            towarzystwo_id=zaimportowany["towarzystwoId"],
            okres=date(2026, 9, 1),
            plik_hash="drugi",
            suma_kontrolna_grosze=None,
        )
        s.add(
            Transakcja(
                batch=batch,
                produkt=s.scalars(select(Produkt).where(Produkt.kod_produktu == "SM")).one(),
                ofwca=s.scalars(select(Ofwca).where(Ofwca.imie_nazwisko == "Jan Testowy")).one(),
                nr_polisy="900000099",
                data_sprzedazy=date(2026, 9, 3),
                typ_polisy=None,
                czy_ac=False,
                czy_korekta=False,
                podstawa_grosze=100000,
                prowizja_tu_grosze=11000,
            )
        )
        s.commit()
        batch_id = batch.id
    engine.dispose()
    return batch_id


def test_transakcje_tylko_z_tego_importu(api, zaimportowany, drugi_import):
    assert len(api.get(f"/api/importy/{zaimportowany['id']}/transakcje").json()) == 7
    drugie = api.get(f"/api/importy/{drugi_import}/transakcje").json()
    assert [t["nrPolisy"] for t in drugie] == ["900000099"]


def test_lista_importow_najnowszy_okres_pierwszy_sumy_osobno(api, zaimportowany, drugi_import):
    lista = api.get("/api/importy").json()

    assert [i["okres"] for i in lista] == ["2026-09", "2026-08"]
    wrzesien = lista[0]
    assert wrzesien["liczbaTransakcji"] == 1
    assert wrzesien["sumaPodstawy"] == 1000
    assert wrzesien["sumaProwizjiTu"] == 110
    assert wrzesien["sumaKontrolnaRaportu"] is None
    assert lista[1] == zaimportowany


def test_import_plik_bez_wymaganej_kolumny_422(api, tmp_path):
    from openpyxl import load_workbook

    wb = load_workbook(RAPORT)
    ws = wb["Plik prowizyjny"]
    ws.delete_cols(next(c.column for c in ws[2] if c.value == "OFWCA"))
    plik = tmp_path / "bez_ofwca.xlsx"
    wb.save(plik)

    odpowiedz = _wyslij(api, _id_tu(api), tresc=plik.read_bytes())

    assert odpowiedz.status_code == 422
    assert "Brak kolumn: OFWCA" in odpowiedz.json()["detail"]
    assert api.get("/api/importy").json() == []


def test_import_key_error_to_blad_programu_nie_422(api, monkeypatch):
    """KeyError z serwisu to bug w kodzie: nie zamieniamy go na 422."""
    import app.api.importy as importy

    def zepsuty(*args, **kwargs):
        raise KeyError("bug")

    monkeypatch.setattr(importy, "importuj_raport", zepsuty)

    with pytest.raises(KeyError):
        _wyslij(api, _id_tu(api))


# ---------- DELETE /api/importy/{id} ----------


def test_usun_import_204_i_znika_z_listy(api):
    import_id = _wyslij(api, _id_tu(api)).json()["id"]

    odpowiedz = api.delete(f"/api/importy/{import_id}")

    assert odpowiedz.status_code == 204
    assert odpowiedz.content == b""
    assert api.get("/api/importy").json() == []
    assert api.get(f"/api/importy/{import_id}/transakcje").status_code == 404


def test_usun_import_nieznany_404(api):
    odpowiedz = api.delete("/api/importy/999")

    assert odpowiedz.status_code == 404
    assert odpowiedz.json()["detail"] == "Nie ma takiego importu"


def test_usun_import_potem_ten_sam_plik_201(api):
    import_id = _wyslij(api, _id_tu(api)).json()["id"]
    api.delete(f"/api/importy/{import_id}")

    odpowiedz = _wyslij(api, _id_tu(api))

    assert odpowiedz.status_code == 201
