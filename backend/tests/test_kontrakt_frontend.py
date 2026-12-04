from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]


def test_models_ts_frontendu_identyczny_z_kontraktem():
    """frontend/src/app/api/models.ts to kopia docs/models.ts (kontrakt = zrodlo prawdy)."""
    kontrakt = (KORZEN / "docs" / "models.ts").read_text(encoding="utf-8")
    frontend = (KORZEN / "frontend" / "src" / "app" / "api" / "models.ts").read_text(
        encoding="utf-8"
    )
    assert frontend == kontrakt
