from datetime import date
from decimal import Decimal

from app.services.stawki import load_stawki_z_bazy
from app.tables import Ofwca, OfwcaAlias, Produkt, StawkaTable, Towarzystwo


def test_jedna_stawka_dwa_aliasy(session):
    t = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    o = Ofwca(imie_nazwisko="Jan Testowy")
    a1 = OfwcaAlias(alias="jtestowy", ofwca=o, towarzystwo=t)
    a2 = OfwcaAlias(alias="jtest", ofwca=o, towarzystwo=t)
    p = Produkt(kod_produktu="CP UNIQA", towarzystwo=t)
    st = StawkaTable(
        ofwca=o,
        produkt=p,
        procent_setne=900,
        data_od=date(2026, 1, 1),
        aneks_ref="ANEKS-001",
    )
    session.add_all([t, o, a1, a2, p, st])
    session.commit()

    wynik = load_stawki_z_bazy(session, t.id)
    assert len(wynik) == 2
    assert {s.ofwca_alias for s in wynik} == {"jtestowy", "jtest"}
    assert wynik[0].kod_produktu == "CP UNIQA"
    assert wynik[0].procent == Decimal(9)


def test_stawka_pola_z_wartosciami(session):
    t = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    o = Ofwca(imie_nazwisko="Jan Testowy")
    a = OfwcaAlias(alias="jtestowy", ofwca=o, towarzystwo=t)
    p = Produkt(kod_produktu="CP UNIQA", towarzystwo=t)
    st = StawkaTable(
        ofwca=o,
        produkt=p,
        typ_polisy="wznowienie",
        czy_ac=True,
        procent_setne=1235,
        data_od=date(2026, 1, 1),
        data_do=date(2026, 12, 31),
        aneks_ref="ANEKS-001",
    )
    session.add_all([t, o, a, p, st])
    session.commit()

    wynik = load_stawki_z_bazy(session, t.id)

    assert len(wynik) == 1
    assert wynik[0].ofwca_alias == a.alias
    assert wynik[0].kod_produktu == p.kod_produktu
    assert wynik[0].typ_polisy == st.typ_polisy
    assert wynik[0].czy_ac is True
    assert wynik[0].procent == Decimal("12.35")
    assert wynik[0].data_od == st.data_od
    assert wynik[0].data_do == st.data_do
    assert wynik[0].aneks_ref == st.aneks_ref
    assert wynik[0].id == st.id

def test_tylko_stawki_i_aliasy_z_tego_tu(session):
    t1 = Towarzystwo(nazwa="UNIQA", parser_key="uniqa_panel")
    t2 = Towarzystwo(nazwa="PZU", parser_key="pzu")
    o = Ofwca(imie_nazwisko="Jan Testowy")
    a1 = OfwcaAlias(alias="jtestowy", ofwca=o, towarzystwo=t1)
    a2 = OfwcaAlias(alias="jtest_pzu", ofwca=o, towarzystwo=t2)
    p1 = Produkt(kod_produktu="CP UNIQA", towarzystwo=t1)
    p2 = Produkt(kod_produktu="OC PZU", towarzystwo=t2)

    st1 = StawkaTable(
        ofwca=o,
        produkt=p1,
        procent_setne=900,
        data_od=date(2026, 1, 1),
        aneks_ref="ANEKS-001",
    )
    st2 = StawkaTable(
        ofwca=o,
        produkt=p2,
        procent_setne=1100,
        data_od=date(2026, 1, 1),
        aneks_ref="ANEKS-001",
    )
    session.add_all([t1, t2, o, a1, a2, p1, p2, st1, st2])
    session.commit()

    wynik = load_stawki_z_bazy(session, t1.id)

    assert len(wynik) == 1
    assert wynik[0].kod_produktu == "CP UNIQA"
    assert wynik[0].ofwca_alias == "jtestowy"
    assert wynik[0].procent == Decimal(9)
