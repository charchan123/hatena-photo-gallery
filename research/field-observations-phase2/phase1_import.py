"""Load the immutable Phase 1 snapshot outside the checkout, with its guide context."""
import importlib.util
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def load(cache):
    source=cache/"research/field-weather-phase1"
    for name in ("weather","weather_report","analysis"):
        sys.modules.pop(name,None)
    sys.path.insert(0,str(source))
    try:
        import analysis
    finally:
        sys.path.pop(0)
    return analysis
