from pathlib import Path


def test_uniqa_fixture_exists():
    fixture_path = Path(__file__).parent / "fixtures" / "uniqa_panel_agenta_sample.xlsx"
    assert fixture_path.exists()
