from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from app.parsers.models import ParsedTransaction
from app.services.prowizja import (
    BrakDaty,
    BrakStawki,
    KilkaStawek,
    oblicz_prowizje,
    wybierz_stawke,
)

BASE_TX = ParsedTransaction(
    nr_polisy="900000001",
    kod_produktu="CP UNIQA",
    ofwca_alias="Jan Testowy",
    data_sprzedazy=date(2026, 8, 17),
    typ_polisy="wznowienie",
    czy_korekta=False,
    czy_ac=False,
    podstawa=Decimal("1000"),
    prowizja_tu=Decimal("110.00"),
)


def test_cp_uniqa_bez_ac_wybiera_9(stawki):
    assert wybierz_stawke(BASE_TX, stawki).procent == Decimal(9)


def test_cp_uniqa_z_ac_wybiera_13(stawki):
    tx = replace(BASE_TX, czy_ac=True)
    assert wybierz_stawke(tx, stawki).procent == Decimal(13)


def test_sm_2026_wybiera_20(stawki):
    tx = replace(BASE_TX, kod_produktu="SM", data_sprzedazy=date(2026, 8, 8))
    assert wybierz_stawke(tx, stawki).procent == Decimal(20)


def test_sm_2025_wybiera_18(stawki):
    tx = replace(BASE_TX, kod_produktu="SM", data_sprzedazy=date(2025, 6, 10))
    assert wybierz_stawke(tx, stawki).procent == Decimal(18)


def test_cp_pevno_bez_ac_wybiera_9(stawki):
    tx = replace(BASE_TX, kod_produktu="CP PEVNO")
    assert wybierz_stawke(tx, stawki).procent == Decimal(9)


def test_cp_pevno_z_ac_wybiera_9(stawki):
    tx = replace(BASE_TX, kod_produktu="CP PEVNO", czy_ac=True)
    assert wybierz_stawke(tx, stawki).procent == Decimal(9)


def test_prowizja_1000_po_9_to_90():
    assert oblicz_prowizje(Decimal(1000), Decimal(9)) == Decimal("90.00")


def test_zaokraglenie_pol_grosza_w_gore():
    assert oblicz_prowizje(Decimal("0.50"), Decimal(9)) == Decimal("0.05")


def test_korekta_pol_grosza():
    assert oblicz_prowizje(Decimal("-0.50"), Decimal(9)) == Decimal("-0.05")


def test_korekta_wiersz5_minus_18(stawki):
    tx = replace(
        BASE_TX,
        podstawa=Decimal(-200),
        czy_korekta=True,
        data_sprzedazy=date(2026, 8, 20),
    )
    stawka = wybierz_stawke(tx, stawki)
    assert oblicz_prowizje(tx.podstawa, stawka.procent) == Decimal("-18.00")

def test_brak_stawki_rzuca_blad(stawki):
    tx = replace(BASE_TX, kod_produktu="TK")
    with pytest.raises(ValueError, match="Brak stawki"):
        wybierz_stawke(tx, stawki)

def test_brak_daty_rzuca_blad(stawki):
    tx = replace(BASE_TX, data_sprzedazy=None)
    with pytest.raises(ValueError, match="Brak daty"):
        wybierz_stawke(tx, stawki)

def test_dwie_pasujace_stawki_rzuca_blad(stawki):
    zle_stawki = stawki + [replace(stawki[0], procent=Decimal(10))]
    with pytest.raises(ValueError, match="Więcej niż jedna stawka"):
        wybierz_stawke(BASE_TX, zle_stawki)

def test_dwie_pasujace_stawki_komunikat_tylko_pasujace_aneksy(stawki):
    # stawki[0] pasuje do BASE_TX (CP UNIQA, bez AC); "SM" nie pasuje
    pasujaca_a = replace(stawki[0], aneks_ref="ANEKS-PASUJE-A")
    pasujaca_b = replace(stawki[0], procent=Decimal(10), aneks_ref="ANEKS-PASUJE-B")
    niepasujaca = replace(stawki[0], kod_produktu="SM", aneks_ref="ANEKS-NIE-PASUJE")

    with pytest.raises(ValueError, match="Więcej niż jedna stawka") as blad:
        wybierz_stawke(BASE_TX, [pasujaca_a, niepasujaca, pasujaca_b])
    komunikat = str(blad.value)
    assert "ANEKS-PASUJE-A" in komunikat
    assert "ANEKS-PASUJE-B" in komunikat
    assert "ANEKS-NIE-PASUJE" not in komunikat
    assert "aneks" in komunikat
    assert "ankes" not in komunikat

def test_wlascicielka_bez_stawek_rzuca_blad(stawki):
    tx = replace(BASE_TX, ofwca_alias="Właścicielka Demo")
    with pytest.raises(ValueError, match="Brak stawki"):
        wybierz_stawke(tx, stawki)


# ---------- rodzaj problemu (ekran Do wyjasnienia) ----------


def test_brak_stawki_to_brak_stawki_i_value_error(stawki):
    tx = replace(BASE_TX, kod_produktu="TK")
    with pytest.raises(BrakStawki) as blad:
        wybierz_stawke(tx, stawki)
    assert isinstance(blad.value, ValueError)
    assert blad.value.problem == "brak_stawki"


def test_brak_daty_to_brak_daty(stawki):
    tx = replace(BASE_TX, data_sprzedazy=None)
    with pytest.raises(BrakDaty) as blad:
        wybierz_stawke(tx, stawki)
    assert isinstance(blad.value, ValueError)
    assert blad.value.problem == "brak_daty"


def test_dwie_stawki_to_kilka_stawek(stawki):
    zle_stawki = stawki + [replace(stawki[0], procent=Decimal(10))]
    with pytest.raises(KilkaStawek) as blad:
        wybierz_stawke(BASE_TX, zle_stawki)
    assert isinstance(blad.value, ValueError)
    assert blad.value.problem == "kilka_stawek"
