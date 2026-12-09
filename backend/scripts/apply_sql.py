"""Run SQL files against DATABASE_URL (backend/.env), in order, each in one transaction.

    .venv/Scripts/python.exe scripts/apply_sql.py db/migrate_006_v2_security.sql db/seed.sql
"""
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import DATABASE_URL  # noqa: E402

with psycopg.connect(DATABASE_URL, prepare_threshold=None) as conn:
    for name in sys.argv[1:]:
        conn.execute(Path(name).read_text(encoding="utf-8"))
        conn.commit()
        print("applied", name)
