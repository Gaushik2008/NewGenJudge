"""uv run python scripts/load_legal_data.py  — load committed legal packs into the database."""
import sys

sys.path.insert(0, "packages")
from ngj.legal_engine.loader import load_packs
from ngj.precedent_engine.corpus import load_judgments
from ngj.shared.db import SessionLocal

with SessionLocal() as session:
    print(f"loaded {load_packs(session)} statute pack(s)")
    print(f"loaded {load_judgments(session)} judgment pack(s)")
