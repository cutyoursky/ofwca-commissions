def _po(lista, **pola):
    """Jedyny element listy JSON o podanych polach."""
    pasujace = [e for e in lista if all(e[k] == v for k, v in pola.items())]
    assert len(pasujace) == 1, pasujace
    return pasujace[0]


def _id_uniqa(api) -> int:
    return _po(api.get("/api/towarzystwa").json(), nazwa="UNIQA")["id"]


def test_towarzystwa(api):
    odpowiedz = api.get("/api/towarzystwa")

    assert odpowiedz.status_code == 200
    uniqa = _po(odpowiedz.json(), nazwa="UNIQA")
    assert uniqa["parserKey"] == "uniqa_panel"
    assert isinstance(uniqa["id"], int)
    assert set(uniqa) == {"id", "nazwa", "parserKey"}


def test_produkty_camel_case_i_filtr_tu(api):
    tu = _id_uniqa(api)
    produkty = api.get("/api/produkty", params={"towarzystwoId": tu}).json()

    assert {p["kodProduktu"] for p in produkty} == {"CP UNIQA", "CP PEVNO", "SM"}
    assert all(p["towarzystwoId"] == tu for p in produkty)
    assert set(produkty[0]) == {"id", "towarzystwoId", "kodProduktu"}
    assert api.get("/api/produkty", params={"towarzystwoId": tu + 999}).json() == []


def test_ofwca_rodzaj_i_aliasy(api):
    tu = _id_uniqa(api)
    osoby = api.get("/api/ofwca").json()

    assert len(osoby) == 4
    jan = _po(osoby, imieNazwisko="Jan Testowy")
    assert jan["rodzaj"] == "ofwca"
    assert jan["aktywny"] is True
    pzu = _po(api.get("/api/towarzystwa").json(), nazwa="PZU")["id"]
    assert sorted(jan["aliasy"], key=lambda a: a["towarzystwoId"]) == sorted(
        [
            {"towarzystwoId": tu, "alias": "Jan Testowy"},
            {"towarzystwoId": pzu, "alias": "JTESTOWY"},
        ],
        key=lambda a: a["towarzystwoId"],
    )
    assert _po(osoby, imieNazwisko="Właścicielka Demo")["rodzaj"] == "wlascicielka"
    assert _po(osoby, imieNazwisko="Pracownik Demo")["rodzaj"] == "pracownik"


def test_stawki_pola(api):
    jan = _po(api.get("/api/ofwca").json(), imieNazwisko="Jan Testowy")
    sm = _po(api.get("/api/produkty").json(), kodProduktu="SM")
    stawki = api.get("/api/stawki", params={"ofwcaId": jan["id"], "produktId": sm["id"]}).json()

    assert len(stawki) == 2
    stara = _po(stawki, dataOd="2025-01-01")
    assert stara["procent"] == 18
    assert stara["dataDo"] == "2025-12-31"
    assert stara["typPolisy"] is None
    assert stara["czyAc"] is None
    assert stara["aneksRef"] == "ANEKS-TEST-0"
    assert _po(stawki, dataOd="2026-01-01")["dataDo"] is None


def test_stawki_bez_filtra_wszystkie(api):
    assert len(api.get("/api/stawki").json()) == 7


def test_stawki_czy_ac(api):
    jan = _po(api.get("/api/ofwca").json(), imieNazwisko="Jan Testowy")
    cp = _po(api.get("/api/produkty").json(), kodProduktu="CP UNIQA")
    stawki = api.get("/api/stawki", params={"ofwcaId": jan["id"], "produktId": cp["id"]}).json()

    assert _po(stawki, czyAc=True)["procent"] == 13
    assert _po(stawki, czyAc=False)["procent"] == 9
