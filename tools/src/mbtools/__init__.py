"""Development tools for the Morning Brief apps. Never shipped in the apps."""

from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SPEC = REPO / "spec"
FIXTURES = SPEC / "fixtures"
