"""Attack + regression tests against the dev database (Supabase).

Every row they create is synthetic and uses the TST prefix (patients TST9xxx, doctor TSTD1,
admin TSTA1, phones 91555...). Everything is deleted again after each test.
The background scheduler is not started; the pool is opened directly.
"""
import secrets
from datetime import datetime, timedelta

import bcrypt
import pytest
from fastapi.testclient import TestClient

from app import otp
from app.db import pool
from app.main import app
from app.schedule import TZ

PHONE_PATIENT = "915550000101"
PHONE_PATIENT2 = "915550000102"
PHONE_FAMILY_A = "915550000201"
PHONE_FAMILY_B = "915550000202"
PHONE_DOCTOR = "915550000301"
PHONE_ADMIN = "915550000302"


def _cleanup(conn):
    conn.execute("delete from sessions where subject_id like 'TST%' or patient_id like 'TST%'")
    conn.execute("delete from staff_devices where staff_id like 'TST%'")
    conn.execute("delete from otp_codes where subject like '%91555%' or subject like '%TST%'")
    conn.execute("delete from rate_events where key like '%testclient%' or key like '%91555%' or key like '%TST%'")
    conn.execute("delete from audit_log where patient_id like 'TST%' or actor_id like 'TST%'")
    conn.execute("delete from approvals where doctor_id like 'TST%'")
    conn.execute("delete from patients where id like 'TST%'")  # cascades docs, items, tasks, family, keys, invites, consents
    conn.execute("delete from doctors where id like 'TST%'")
    conn.execute("delete from admins where id like 'TST%'")


@pytest.fixture(scope="session", autouse=True)
def _pool():
    pool.open()
    yield
    pool.close()


@pytest.fixture
def client():
    return TestClient(app)


class Outbox:
    """Captures OTPs instead of sending them."""

    def __init__(self):
        self.codes: dict[str, str] = {}

    def send(self, phone, code, purpose, language):
        self.codes[phone] = code


@pytest.fixture
def outbox(monkeypatch):
    box = Outbox()
    monkeypatch.setattr(otp, "SENDER", box)
    return box


@pytest.fixture
def world(outbox):
    """Doctor, admin, two patients (TST9003 is registered by desk tests); patient 1 has an approved plan with one dose due today."""
    staff_pw = secrets.token_urlsafe(12)
    pw_hash = bcrypt.hashpw(staff_pw.encode(), bcrypt.gensalt(rounds=4)).decode()
    with pool.connection() as conn:
        _cleanup(conn)
        conn.execute("insert into doctors (id, name, specialty, password_hash, phone) values "
                     "('TSTD1', 'Dr. Test', 'General Medicine', %s, %s)", (pw_hash, PHONE_DOCTOR))
        conn.execute("insert into admins (id, name, password_hash, phone) values ('TSTA1', 'Test Admin', %s, %s)",
                     (pw_hash, PHONE_ADMIN))
        for pid, name in (("TST9001", "Test Patient One"), ("TST9002", "Test Patient Two")):
            conn.execute("insert into patients (id, name, assigned_doctor_id, language) values (%s, %s, 'TSTD1', 'en')",
                         (pid, name))
        tasks = {}
        for pid in ("TST9001", "TST9002"):
            doc = conn.execute(
                """insert into discharge_docs (patient_id, file_path, file_type, raw_text, discharge_date, status)
                   values (%s, 'test/none.txt', 'text', 'Tab. Testamol 500 mg after breakfast', current_date, 'approved')
                   returning id""", (pid,)).fetchone()["id"]
            conn.execute("insert into approvals (doc_id, doctor_id, approved_at) values (%s, 'TSTD1', now())", (doc,))
            item = conn.execute(
                """insert into plan_items (doc_id, type, fields, source_quote)
                   values (%s, 'med', '{"drug": "Testamol", "dose": "500 mg", "time": "09:00"}',
                           'Tab. Testamol 500 mg after breakfast') returning id""", (doc,)).fetchone()["id"]
            at = datetime.now(TZ).replace(hour=9, minute=0, second=0, microsecond=0)
            tasks[pid] = str(conn.execute(
                "insert into tasks (plan_item_id, scheduled_at, slot) values (%s, %s, 'morning') returning id",
                (item, at)).fetchone()["id"])
    yield {"staff_password": staff_pw, "tasks": tasks}
    with pool.connection() as conn:
        _cleanup(conn)


@pytest.fixture
def admin(client, world, outbox):
    return staff_login(client, "management", "TSTA1", world["staff_password"], outbox, PHONE_ADMIN)


def bearer(session: dict) -> dict:
    return {"Authorization": f"Bearer {session['token']}"}


def staff_login(client, role, uid, password, outbox, phone, device="device-test-0001-abcdef"):
    r = client.post("/auth/staff/login", json={"role": role, "id": uid, "password": password, "device_id": device})
    assert r.status_code == 200, r.text
    if r.json().get("otp_required"):
        r = client.post("/auth/staff/verify", json={"role": role, "id": uid, "device_id": device,
                                                    "otp": outbox.codes[phone]})
        assert r.status_code == 200, r.text
    return r.json()


def issue_key(client, admin_session, pid="TST9001") -> str:
    r = client.post(f"/mgmt/patient/{pid}/key", headers=bearer(admin_session))
    assert r.status_code == 200, r.text
    return r.json()["code"]


def claim(client, code, phone, outbox, consent=True):
    r = client.post("/auth/patient/claim", json={"code": code, "phone": phone})
    assert r.status_code == 200, r.text
    return client.post("/auth/patient/claim/verify", json={"code": code, "phone": phone, "otp": outbox.codes[phone],
                                                           "consent": consent})


def patient_session(client, admin_session, outbox, pid="TST9001", phone=PHONE_PATIENT) -> dict:
    r = claim(client, issue_key(client, admin_session, pid), phone, outbox)
    assert r.status_code == 200, r.text
    return r.json()


def invite(client, patient) -> str:
    r = client.post("/family/invites", headers=bearer(patient))
    assert r.status_code == 200, r.text
    return r.json()["code"]


def join(client, code, name, phone, outbox):
    r = client.post("/auth/family/join", json={"code": code, "name": name, "phone": phone})
    assert r.status_code == 200, r.text
    r = client.post("/auth/family/join/verify", json={"code": code, "name": name, "phone": phone,
                                                      "otp": outbox.codes[phone], "consent": True})
    assert r.status_code == 200, r.text
    return r.json()


def expire_in(minutes: int) -> datetime:
    return datetime.now(TZ) + timedelta(minutes=minutes)
