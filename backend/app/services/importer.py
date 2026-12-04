import hashlib
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.parsers import PARSERY
from app.services.kwoty import na_grosze
from app.services.zatwierdzanie import sprawdz_otwarty
from app.tables import ImportBatch, OfwcaAlias, Produkt, Towarzystwo, Transakcja


class PlikJuzZaimportowany(ValueError):
    """Ten sam plik (ten sam hash) jest juz w bazie."""


def hash_pliku(path: Path) -> str:
    """Odcisk zawartosci pliku (SHA-256): ten sam plik = ten sam hash."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def importuj_raport(session: Session, path: Path, nazwa_tu: str) -> ImportBatch:
    tu = session.scalars(select(Towarzystwo).where(Towarzystwo.nazwa == nazwa_tu)).one()
    parse = PARSERY.get(tu.parser_key)
    if parse is None:
        raise ValueError(f"Brak parsera dla {tu.nazwa} ({tu.parser_key})")
    raport = parse(path)
    plik_hash = hash_pliku(path)
    if (
        session.scalars(
            select(ImportBatch).where(ImportBatch.plik_hash == plik_hash)
        ).first()
        is not None
    ):
        raise PlikJuzZaimportowany(f"Plik {Path(path).name} był już zaimportowany")
    sprawdz_otwarty(session, raport.summary.okres)

    aliasy = {
        a.alias: a
        for a in session.scalars(
            select(OfwcaAlias).where(OfwcaAlias.towarzystwo_id == tu.id)
        ).all()
    }
    nieznane = {tx.ofwca_alias for tx in raport.transactions} - aliasy.keys()
    if nieznane:
        raise ValueError(f"Nieznane aliasy: {', '.join(sorted(nieznane))}")

    suma = raport.summary.suma_kontrolna
    if suma is not None:
        suma_transakcji = sum(tx.prowizja_tu for tx in raport.transactions)
        if suma_transakcji != suma:
            raise ValueError(
                f"Suma kontrolna {suma} różni się od sumy prowizji "
                f"z transakcji {suma_transakcji}"
            )

    istniejace = session.scalars(
        select(Produkt).where(Produkt.towarzystwo_id == tu.id)
    ).all()
    produkty = {p.kod_produktu: p for p in istniejace}

    batch = ImportBatch(
        towarzystwo=tu,
        okres=raport.summary.okres,
        plik_hash=plik_hash,
        suma_kontrolna_grosze=na_grosze(suma) if suma is not None else None,
    )

    for tx in raport.transactions:
        alias = aliasy[tx.ofwca_alias]

        if tx.kod_produktu not in produkty:
            produkty[tx.kod_produktu] = Produkt(
                kod_produktu=tx.kod_produktu, towarzystwo=tu
            )

        session.add(
            Transakcja(
                batch=batch,
                produkt=produkty[tx.kod_produktu],
                ofwca=alias.ofwca,
                nr_polisy=tx.nr_polisy,
                data_sprzedazy=tx.data_sprzedazy,
                typ_polisy=tx.typ_polisy,
                czy_ac=tx.czy_ac,
                czy_korekta=tx.czy_korekta,
                podstawa_grosze=na_grosze(tx.podstawa),
                prowizja_tu_grosze=na_grosze(tx.prowizja_tu),
            )
        )

    return batch


def usun_import(session: Session, batch: ImportBatch) -> None:
    """Usuwa import razem z jego transakcjami; ten sam plik mozna potem wgrac ponownie.

    Produkty utworzone przy imporcie zostaja (to slownik, moga miec stawki).
    Okres zatwierdzony -> OkresZatwierdzony.
    """
    sprawdz_otwarty(session, batch.okres)
    session.execute(delete(Transakcja).where(Transakcja.batch_id == batch.id))
    session.delete(batch)
