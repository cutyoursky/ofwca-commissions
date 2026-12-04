"""Zaleznosci FastAPI wspolne dla wszystkich endpointow."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session


def get_session(request: Request) -> Iterator[Session]:
    """Jedna sesja na jedno zapytanie HTTP; zamykana po odpowiedzi."""
    with Session(request.app.state.engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
