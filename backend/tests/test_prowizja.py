from dataclasses import replace
from datetime import date
from decimal import Decimal

from app.parsers.models import ParsedTransaction
from app.services.prowizja import oblicz_prowizje, wybierz_stawke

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
