"""Parsery raportow TU: Towarzystwo.parser_key -> funkcja parse(path) -> ParsedReport."""

from collections.abc import Callable
from pathlib import Path

from app.parsers import pzu, uniqa_panel
from app.parsers.models import ParsedReport

PARSERY: dict[str, Callable[[Path], ParsedReport]] = {
    "uniqa_panel": uniqa_panel.parse,
    "pzu": pzu.parse,
}
