from pathlib import Path

import pytest
from app.db import make_engine
from app.tables import StawkaTable
from sqlalchemy import delete
from sqlalchemy.orm import Session

RAPORT = Path(__file__).parent / "fixtures" / "uniqa_panel_agenta_sample.xlsx"


@pytest.fixture
def po_imporcie(api):
    tu = next(t["id"] for t in api.get("/api/towarzystwa").json() if t["nazwa"] == "UNIQA")
    odpowiedz = api.post(
        "/api/importy",
        data={"towarzystwoId": str(tu)},
        files={"plik": ("raport.xlsx", RAPORT.read_bytes())},
    )
    assert odpowiedz.status_code == 201, odpowiedz.text
    return api


def test_podsumowanie_kwoty(po_imporcie):
    odpowiedz = po_imporcie.get("/api/podsumowanie/2026-08")

    assert odpowiedz.status_code == 200
    p = odpowiedz.json()
    assert p["okres"] == "2026-08"
    assert p["prowizjaTu"] == 809.25
    assert p["wyplatyOfwca"] == 603.5
    assert p["marza"] == 205.75
    assert set(p) == {
        "okres", "prowizjaTu", "wyplatyOfwca", "marza", "rozliczenia", "status", "dataZatwierdzenia",
    }
    assert p["status"] == "szkic"
    assert p["dataZatwierdzenia"] is None


def test_podsumowanie_rozliczenie_jana(po_imporcie):
    jan_id = next(
        o["id"] for o in po_imporcie.get("/api/ofwca").json() if o["imieNazwisko"] == "Jan Testowy"
    )
    rozliczenia = po_imporcie.get("/api/podsumowanie/2026-08").json()["rozliczenia"]

    assert [r["ofwcaNazwa"] for r in rozliczenia] == ["Anna Przykładowa", "Jan Testowy"]
    assert rozliczenia[1] == {
        "okres": "2026-08",
        "ofwcaId": jan_id,
        "ofwcaNazwa": "Jan Testowy",
        "liczbaTransakcji": 4,
        "sumaPodstawy": 3110.0,
        "kwota": 369.0,
    }


def test_podsumowanie_brak_importow_404(po_imporcie):
    odpowiedz = po_imporcie.get("/api/podsumowanie/2026-09")

    assert odpowiedz.status_code == 404
    assert "09/2026" in odpowiedz.json()["detail"]


@pytest.mark.parametrize("zly", ["2026-13", "08-2026", "2026-8x"])
def test_podsumowanie_zly_okres_422(api, zly):
    odpowiedz = api.get(f"/api/podsumowanie/{zly}")

    assert odpowiedz.status_code == 422
    assert "RRRR-MM" in odpowiedz.json()["detail"]


def test_podsumowanie_brak_stawki_422(po_imporcie, baza_url):
    engine = make_engine(baza_url)
    with Session(engine) as s:
        s.execute(delete(StawkaTable))
        s.commit()
    engine.dispose()

    odpowiedz = po_imporcie.get("/api/podsumowanie/2026-08")

    assert odpowiedz.status_code == 422
    assert "Brak stawki" in odpowiedz.json()["detail"]
