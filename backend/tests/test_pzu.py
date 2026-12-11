from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from app.parsers.pzu import _na_date, _na_decimal, _typ_polisy, parse

FIXTURE = Path(__file__).parent / "fixtures" / "pzu_sample.xlsx"


@pytest.fixture(scope="module")
def raport():
    return parse(FIXTURE)


def test_okres_z_parametrow_raportu(raport):
    assert raport.summary.okres == date(2026, 9, 1)


def test_suma_kontrolna_z_wiersza_podsumowanie(raport):
    assert raport.summary.suma_kontrolna == Decimal("504.66")


def test_szesc_transakcji_bez_wiersza_podsumowania(raport):
    assert len(raport.transactions) == 6
    assert all(t.nr_polisy.startswith("PZU-TEST-") for t in raport.transactions)


def test_pierwsza_transakcja_wszystkie_pola(raport):
    t = raport.transactions[0]
    assert t.nr_polisy == "PZU-TEST-0001"
    assert t.kod_produktu == "PZU Auto OC"
    assert t.ofwca_alias == "JTESTOWY"
    assert t.data_sprzedazy == date(2026, 9, 3)
    assert t.typ_polisy == "nowa"
    assert t.czy_korekta is False
    assert t.czy_ac is False
    assert t.podstawa == Decimal("1200.00")
    assert t.prowizja_tu == Decimal("108.00")


def test_umowa_ac_to_produkt_z_flaga_ac(raport):
    t = raport.transactions[1]
    assert t.kod_produktu == "PZU Auto AC"
    assert t.czy_ac is True
    assert t.typ_polisy == "wznowienie"
    assert t.podstawa == Decimal("2500.50")
    assert t.prowizja_tu == Decimal("300.06")


def test_wznowienie_aktywne_to_wznowienie(raport):
    t = raport.transactions[2]
    assert t.typ_polisy == "wznowienie"
    assert t.ofwca_alias == "APRZYKLADOWA"


def test_anulowanie_to_korekta_z_ujemna_podstawa(raport):
    t = raport.transactions[3]
    assert t.czy_korekta is True
    assert t.podstawa == Decimal("-400.00")
    assert t.prowizja_tu == Decimal("-36.00")


def test_tysiace_ze_spacja(raport):
    t = raport.transactions[4]
    assert t.kod_produktu == "OC zawodowe pozostałe"
    assert t.podstawa == Decimal("6000.00")


def test_suma_prowizji_transakcji_rowna_sumie_kontrolnej(raport):
    assert sum(t.prowizja_tu for t in raport.transactions) == raport.summary.suma_kontrolna


def test_pesel_nie_trafia_do_transakcji(raport):
    for t in raport.transactions:
        assert "PESEL" not in repr(t)


@pytest.mark.parametrize(
    ("wartosc", "oczekiwana"),
    [
        ("6 113,00", Decimal("6113.00")),
        ("6\xa0113,00", Decimal("6113.00")),  # twarda spacja jako separator tysiecy
        ("-400,00", Decimal("-400.00")),
        ("12,5", Decimal("12.5")),
        (1200, Decimal("1200")),
        (300.06, Decimal("300.06")),
        (292.84000000000015, Decimal("292.84")),  # wynik formuly SUMA w Excelu (float)
        (None, Decimal(0)),
        ("", Decimal(0)),
    ],
)
def test_na_decimal(wartosc, oczekiwana):
    assert _na_decimal(wartosc) == oczekiwana


def test_na_decimal_zaokragla_float_do_grosza():
    assert str(_na_decimal(292.84000000000015)) == "292.84"
    assert str(_na_decimal(0.005)) == "0.01"  # ROUND_HALF_UP


def test_na_decimal_zly_tekst():
    with pytest.raises(ValueError, match="abc"):
        _na_decimal("abc")


@pytest.mark.parametrize(
    ("wartosc", "oczekiwana"),
    [
        (datetime(2026, 9, 3, 0, 0), date(2026, 9, 3)),
        ("2026-09-03", date(2026, 9, 3)),
        ("03.09.2026", date(2026, 9, 3)),
        (None, None),
        ("", None),
    ],
)
def test_na_date(wartosc, oczekiwana):
    assert _na_date(wartosc) == oczekiwana


@pytest.mark.parametrize(
    ("wartosc", "oczekiwany"),
    [
        ("Nowy biznes", "nowa"),
        ("Wznowienie pasywne", "wznowienie"),
        ("Wznowienie aktywne", "wznowienie"),
        (None, None),
    ],
)
def test_typ_polisy(wartosc, oczekiwany):
    assert _typ_polisy(wartosc) == oczekiwany


def test_nieznany_typ_polisy_to_blad():
    with pytest.raises(ValueError, match="Cesja"):
        _typ_polisy("Cesja")


def _kopia_bez_kolumny(tmp_path, kolumna: str) -> Path:
    wb = load_workbook(FIXTURE)
    ws = wb.active
    for komorka in ws[5]:
        if komorka.value == kolumna:
            komorka.value = "Inna kolumna"
    sciezka = tmp_path / "zmieniony.xlsx"
    wb.save(sciezka)
    return sciezka


def test_brak_kolumny_to_blad_z_nazwa(tmp_path):
    with pytest.raises(ValueError, match="Użytkownik prowizyjny.*PZU"):
        parse(_kopia_bez_kolumny(tmp_path, "Użytkownik prowizyjny"))


def test_plik_bez_naglowkow_pzu_to_blad(tmp_path):
    wb = Workbook()
    wb.active.append(["coś", "zupełnie", "innego"])
    sciezka = tmp_path / "inny.xlsx"
    wb.save(sciezka)
    with pytest.raises(ValueError, match="PZU"):
        parse(sciezka)


def test_raport_uniqa_to_blad():
    uniqa = Path(__file__).parent / "fixtures" / "uniqa_panel_agenta_sample.xlsx"
    with pytest.raises(ValueError, match="PZU"):
        parse(uniqa)


def test_brak_okresu_w_parametrach_to_blad(tmp_path):
    wb = load_workbook(FIXTURE)
    wb.active["B2"] = "USO: TEST"
    sciezka = tmp_path / "bez_okresu.xlsx"
    wb.save(sciezka)
    with pytest.raises(ValueError, match="Okres rozliczeniowy"):
        parse(sciezka)


def test_brak_wiersza_podsumowania_to_brak_sumy_kontrolnej(tmp_path):
    wb = load_workbook(FIXTURE)
    ws = wb.active
    ws.delete_rows(ws.max_row)
    sciezka = tmp_path / "bez_podsumowania.xlsx"
    wb.save(sciezka)
    raport = parse(sciezka)
    assert raport.summary.suma_kontrolna is None
    assert len(raport.transactions) == 6


def test_suma_kontrolna_jako_float_z_formuly_zaokraglona_do_grosza(tmp_path):
    # W prawdziwym raporcie "Podsumowanie:" bywa formula; Excel zapisuje wynik jako float z szumem.
    wb = load_workbook(FIXTURE)
    ws = wb.active
    kolumna = [c.value for c in ws[ws.max_row - 6 - 1]].index("Kwota prowizji") + 1
    ws.cell(row=ws.max_row, column=kolumna).value = 504.66000000000014
    sciezka = tmp_path / "suma_float.xlsx"
    wb.save(sciezka)
    raport = parse(sciezka)
    assert str(raport.summary.suma_kontrolna) == "504.66"
    assert sum(t.prowizja_tu for t in raport.transactions) == raport.summary.suma_kontrolna
