def _id(lista, **pola) -> int:
    pasujace = [e for e in lista if all(e[k] == v for k, v in pola.items())]
    assert len(pasujace) == 1, pasujace
    return pasujace[0]["id"]


def _nowa(api, **zmiany) -> dict:
    """Stawka Anny na SM (w fixture Anna nie ma stawki na SM)."""
    dane = {
        "ofwcaId": _id(api.get("/api/ofwca").json(), imieNazwisko="Anna Przykładowa"),
        "produktId": _id(api.get("/api/produkty").json(), kodProduktu="SM"),
        "typPolisy": None,
        "czyAc": None,
        "procent": 12.5,
        "dataOd": "2026-01-01",
        "dataDo": None,
        "aneksRef": "ANEKS-NOWY",
    }
    dane.update(zmiany)
    return dane


# ---------- POST /api/stawki ----------


def test_dodaj_stawke_201_i_jest_na_liscie(api):
    dane = _nowa(api, typPolisy="nowa", czyAc=True, dataDo="2026-12-31")

    odpowiedz = api.post("/api/stawki", json=dane)

    assert odpowiedz.status_code == 201
    stawka = odpowiedz.json()
    assert stawka == {"id": stawka["id"], **dane}
    assert stawka in api.get("/api/stawki").json()


def test_dodaj_stawke_nakladanie_422_po_polsku(api):
    jan = _id(api.get("/api/ofwca").json(), imieNazwisko="Jan Testowy")

    odpowiedz = api.post("/api/stawki", json=_nowa(api, ofwcaId=jan, dataOd="2026-06-01"))

    assert odpowiedz.status_code == 422
    assert "nakłada się" in odpowiedz.json()["detail"]


def test_dodaj_stawke_brak_pola_422_tekst(api):
    dane = _nowa(api)
    del dane["procent"]

    odpowiedz = api.post("/api/stawki", json=dane)

    assert odpowiedz.status_code == 422
    detail = odpowiedz.json()["detail"]
    assert isinstance(detail, str)
    assert "procent" in detail


def test_dodaj_stawke_zly_typ_polisy_422(api):
    odpowiedz = api.post("/api/stawki", json=_nowa(api, typPolisy="stara"))

    assert odpowiedz.status_code == 422
    assert "typPolisy" in odpowiedz.json()["detail"]


# ---------- PUT /api/stawki/{id} ----------


def test_zmien_stawke_200(api):
    id_ = api.post("/api/stawki", json=_nowa(api)).json()["id"]
    dane = _nowa(api, procent=13, dataDo="2026-06-30", aneksRef="ANEKS-POPRAWKA")

    odpowiedz = api.put(f"/api/stawki/{id_}", json=dane)

    assert odpowiedz.status_code == 200
    assert odpowiedz.json() == {"id": id_, **dane}


def test_zmien_nieznana_stawke_404(api):
    odpowiedz = api.put("/api/stawki/999", json=_nowa(api))

    assert odpowiedz.status_code == 404
    assert odpowiedz.json()["detail"] == "Nie ma takiej stawki"


def test_zmien_zle_dane_422_bez_zmian(api):
    id_ = api.post("/api/stawki", json=_nowa(api)).json()["id"]

    odpowiedz = api.put(f"/api/stawki/{id_}", json=_nowa(api, procent=0))

    assert odpowiedz.status_code == 422
    stawka = next(s for s in api.get("/api/stawki").json() if s["id"] == id_)
    assert stawka["procent"] == 12.5


# ---------- DELETE /api/stawki/{id} ----------


def test_usun_stawke_204(api):
    id_ = api.post("/api/stawki", json=_nowa(api)).json()["id"]

    odpowiedz = api.delete(f"/api/stawki/{id_}")

    assert odpowiedz.status_code == 204
    assert all(s["id"] != id_ for s in api.get("/api/stawki").json())


def test_usun_nieznana_stawke_404(api):
    odpowiedz = api.delete("/api/stawki/999")

    assert odpowiedz.status_code == 404
    assert odpowiedz.json()["detail"] == "Nie ma takiej stawki"
