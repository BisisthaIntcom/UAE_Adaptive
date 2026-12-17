"""Create and seed both edition databases (also happens automatically on first app launch)."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from utils.region import REGIONS, db_path
from utils.demo_data import ensure_demo_data
import sqlite3
from utils import db


class _R:  # minimal stand-in so init_db targets a specific edition outside Streamlit
    pass


for key in REGIONS:
    import utils.region as region
    region.current_key = lambda k=key: k
    db.current_key = region.current_key
    db.db_path = lambda k=key: region.db_path(k)
    db.init_db()
    conn = sqlite3.connect(region.db_path(key))
    n = conn.execute("SELECT COUNT(DISTINCT student_name) FROM diagnostic_results").fetchone()[0]
    print(f"{REGIONS[key]['name']}: {n} students seeded -> {os.path.basename(region.db_path(key))}")
    conn.close()
