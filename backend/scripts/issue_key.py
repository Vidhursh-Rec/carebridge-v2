"""Dev helper until the desk screen exists (Package 2): issue a patient's QR key and print it.

    .venv/Scripts/python.exe scripts/issue_key.py P1001

Any older key for that patient stops working. The code is printed once and stored only as a hash.
"""
import sys
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import CLAIM_LINK_BASE, DATABASE_URL  # noqa: E402
from app.security import format_code, hash_secret, new_code  # noqa: E402

pid = sys.argv[1].upper()
with psycopg.connect(DATABASE_URL, prepare_threshold=None, row_factory=dict_row) as conn:
    if not conn.execute("select 1 from patients where id = %s", (pid,)).fetchone():
        sys.exit(f"No patient {pid}")
    conn.execute("update patient_keys set revoked_at = now() where patient_id = %s and used_at is null "
                 "and revoked_at is null", (pid,))
    code = new_code()
    conn.execute("insert into patient_keys (patient_id, token_hash, created_by) values (%s, %s, 'script')",
                 (pid, hash_secret(code)))
    conn.execute("""insert into audit_log (actor_id, actor_role, action, target_type, patient_id)
                    values ('script', 'management', 'key.issue', 'patient_key', %s)""", (pid,))
print(f"{pid}: {format_code(code)}  ({CLAIM_LINK_BASE}{code})")
