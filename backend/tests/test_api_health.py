def test_health_ok_i_baza_odpowiada(api):
    odpowiedz = api.get("/api/health")

    assert odpowiedz.status_code == 200
    assert odpowiedz.json() == {"status": "ok", "baza": "ok"}


def test_nieznany_adres_404(api):
    assert api.get("/api/nie-ma-takiego").status_code == 404


def test_klient_testowy_na_httpx2():
    """Starlette TestClient na httpx2 (stary httpx = ostrzezenie przy kazdym uruchomieniu testow)."""
    import starlette.testclient

    assert starlette.testclient.httpx.__name__ == "httpx2"
