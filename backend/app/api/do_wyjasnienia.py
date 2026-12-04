"""Ekran 'Do wyjasnienia': transakcje, dla ktorych program nie wyliczyl prowizji."""

from fastapi import APIRouter

from app.api.deps import SessionDep
from app.api.importy import transakcja_out
from app.api.schemas import TransakcjaOut
from app.services.rozliczenie import do_wyjasnienia

router = APIRouter(prefix="/api/do-wyjasnienia")


@router.get("")
def lista_do_wyjasnienia(session: SessionDep) -> list[TransakcjaOut]:
    return [transakcja_out(o) for o in do_wyjasnienia(session)]
