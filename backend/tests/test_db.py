from sqlalchemy import text
from sqlalchemy.orm import Session

def test_session_wykonuje_zapytanie(session: Session):
    session.execute(text("SELECT 1")).scalar_one()
