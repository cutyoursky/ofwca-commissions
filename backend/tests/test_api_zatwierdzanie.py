from datetime import date
from pathlib import Path

import pytest
from app.db import make_engine
from app.tables import StawkaTable
from sqlalchemy import delete, update
from sqlalchemy.orm import Session

RAPORT = Path(__file__).parent / "fixtures" / "uniqa_panel_agenta_sample.xlsx"
ZATWIERDZENIE = "/api/podsumowanie/2026-08/zatwierdzenie"


def _wyslij(api, nazwa="raport.xlsx", tresc=None):
    tu = next(t["id"] for t in api.get("/api/towarzystwa").json() if t["nazwa"] == "UNIQA")
    return api.post(
        "/api/importy",
        data={"towarzystwoId": str(tu)},
        files={"plik": (nazwa, tresc or RAPORT.read_bytes())},
    )


@pytest.fixture
def po_imporcie(api):
    odpowiedz = _wyslij(api)
    assert odpowiedz.status_code == 201, odpowiedz.text
    return api, odpowiedz.json()


def _w_bazie(baza_url, polecenie):
    engine = make_engine(baza_url)
    with Session(engine) as s:
        s.execute(polecenie)
        s.commit()
    engine.dispose()


# ---------- POST /api/podsumowanie/{okres}/zatwierdzenie ----------


def test_zatwierdz_200_status_i_data(po_imporcie):
    api, _ = po_imporcie

    odpowiedz = api.post(ZATWIERDZENIE)

    assert odpowiedz.status_code == 200
    p = odpowiedz.json()
    assert p["status"] == "zatwierdzone"
    assert p["dataZatwierdzenia"] == date.today().isoformat()
    assert p["wyplatyOfwca"] == 603.5
    assert api.get("/api/podsumowanie/2026-08").json()["status"] == "zatwierdzone"


def test_zatwierdzone_podsumowanie_mimo_zmiany_stawek(po_imporcie, baza_url):
    api, _ = po_imporcie
    api.post(ZATWIERDZENIE)

    _w_bazie(baza_url, update(StawkaTable).values(procent_setne=StawkaTable.procent_setne * 2))

    assert api.get("/api/podsumowanie/2026-08").json()["wyplatyOfwca"] == 603.5


def test_zatwierdz_drugi_raz_409(po_imporcie):
    api, _ = po_imporcie
    api.post(ZATWIERDZENIE)

    odpowiedz = api.post(ZATWIERDZENIE)

    assert odpowiedz.status_code == 409
    assert "zatwierdzone" in odpowiedz.json()["detail"]


def test_zatwierdz_bez_importow_404(api):
    odpowiedz = api.post(ZATWIERDZENIE)

    assert odpowiedz.status_code == 404
    assert "Brak importów" in odpowiedz.json()["detail"]


def test_zatwierdz_z_problemami_422(po_imporcie, baza_url):
    api, _ = po_imporcie
    _w_bazie(baza_url, delete(StawkaTable))

    odpowiedz = api.post(ZATWIERDZENIE)

    assert odpowiedz.status_code == 422
    assert "do wyjaśnienia" in odpowiedz.json()["detail"]


def test_zatwierdz_zly_okres_422(api):
    assert api.post("/api/podsumowanie/2026-13/zatwierdzenie").status_code == 422


# ---------- DELETE /api/podsumowanie/{okres}/zatwierdzenie ----------


def test_cofnij_204_znow_szkic(po_imporcie):
    api, _ = po_imporcie
    api.post(ZATWIERDZENIE)

    odpowiedz = api.delete(ZATWIERDZENIE)

    assert odpowiedz.status_code == 204
    assert api.get("/api/podsumowanie/2026-08").json()["status"] == "szkic"


def test_cofnij_niezatwierdzone_404(po_imporcie):
    api, _ = po_imporcie

    odpowiedz = api.delete(ZATWIERDZENIE)

    assert odpowiedz.status_code == 404
    assert "nie jest zatwierdzone" in odpowiedz.json()["detail"]


# ---------- blokady: 409 ----------


def test_import_za_zatwierdzony_okres_409(po_imporcie):
    api, _ = po_imporcie
    api.post(ZATWIERDZENIE)

    # ten sam okres, inny plik (inny hash): dopisany bajt na koncu
    odpowiedz = _wyslij(api, "inny.xlsx", RAPORT.read_bytes() + b"\0")

    assert odpowiedz.status_code == 409
    assert "cofnij zatwierdzenie" in odpowiedz.json()["detail"]


def test_usun_import_z_zatwierdzonego_okresu_409(po_imporcie):
    api, batch = po_imporcie
    api.post(ZATWIERDZENIE)

    odpowiedz = api.delete(f"/api/importy/{batch['id']}")

    assert odpowiedz.status_code == 409
    assert len(api.get("/api/importy").json()) == 1


def test_usun_stawke_uzyta_w_zatwierdzonym_409(po_imporcie):
    api, batch = po_imporcie
    api.post(ZATWIERDZENIE)
    uzyta = next(
        t["stawkaId"] for t in api.get(f"/api/importy/{batch['id']}/transakcje").json() if t["stawkaId"]
    )

    odpowiedz = api.delete(f"/api/stawki/{uzyta}")

    assert odpowiedz.status_code == 409
    assert "zamknij" in odpowiedz.json()["detail"]
