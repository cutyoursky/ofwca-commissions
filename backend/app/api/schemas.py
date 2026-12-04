"""Schematy API = typy z docs/models.ts (v0.6).

W Pythonie pola snake_case, w JSON camelCase (alias_generator=to_camel).
"""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, PlainSerializer
from pydantic.alias_generators import to_camel

from app.tables import RodzajOfwca

# Kwota: w backendzie Decimal, w JSON liczba (docs/models.ts: Kwota = number).
# Zamiana na float dopiero przy wysylce - liczymy zawsze na Decimal.
Kwota = Annotated[Decimal, PlainSerializer(float, return_type=float)]

# Okres: 'YYYY-MM'
Okres = Annotated[date, PlainSerializer(lambda d: f"{d:%Y-%m}", return_type=str)]


ProblemTransakcji = Literal["brak_stawki", "brak_daty", "kilka_stawek"]


class ApiModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, populate_by_name=True, from_attributes=True
    )


class TowarzystwoOut(ApiModel):
    id: int
    nazwa: str
    parser_key: str


class ProduktOut(ApiModel):
    id: int
    towarzystwo_id: int
    kod_produktu: str


class OfwcaAliasOut(ApiModel):
    towarzystwo_id: int
    alias: str


class OfwcaOut(ApiModel):
    id: int
    imie_nazwisko: str
    aktywny: bool
    rodzaj: RodzajOfwca
    aliasy: list[OfwcaAliasOut]


class StawkaOut(ApiModel):
    id: int
    ofwca_id: int
    produkt_id: int
    typ_polisy: str | None
    czy_ac: bool | None
    procent: Kwota
    data_od: date
    data_do: date | None
    aneks_ref: str


class StawkaZapisIn(ApiModel):
    """Body POST/PUT /api/stawki = StawkaZapis z docs/models.ts (Stawka bez id)."""

    ofwca_id: int
    produkt_id: int
    typ_polisy: Literal["nowa", "wznowienie"] | None
    czy_ac: bool | None
    procent: Decimal
    data_od: date
    data_do: date | None
    aneks_ref: str


class ImportBatchOut(ApiModel):
    id: int
    towarzystwo_id: int
    okres: Okres
    plik_hash: str
    liczba_transakcji: int
    suma_podstawy: Kwota
    suma_prowizji_tu: Kwota
    suma_kontrolna_raportu: Kwota | None


class TransakcjaOut(ApiModel):
    id: int
    batch_id: int
    nr_polisy: str
    produkt_id: int
    ofwca_id: int
    data_sprzedazy: date | None
    typ_polisy: str | None
    czy_ac: bool
    czy_korekta: bool
    podstawa: Kwota
    prowizja_tu: Kwota
    stawka_id: int | None
    prowizja_ofwca: Kwota | None
    problemy: list[ProblemTransakcji]


class RozliczenieOut(ApiModel):
    okres: Okres
    ofwca_id: int
    ofwca_nazwa: str
    liczba_transakcji: int
    suma_podstawy: Kwota
    kwota: Kwota


class PodsumowanieMiesiacaOut(ApiModel):
    okres: Okres
    prowizja_tu: Kwota
    wyplaty_ofwca: Kwota
    marza: Kwota
    rozliczenia: list[RozliczenieOut]
    status: Literal["szkic", "zatwierdzone"]
    data_zatwierdzenia: date | None
