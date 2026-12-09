"""Package 3: doctor appointments + reminders + call patient, accuracy number, markdown stripping."""
from datetime import date, timedelta

import bcrypt

from app.db import pool
from app.textclean import clean_fields, strip_markdown
from conftest import PHONE_DOCTOR, bearer, staff_login


def _doctor(client, world, outbox):
    return staff_login(client, "doctor", "TSTD1", world["staff_password"], outbox, PHONE_DOCTOR)


def _future(days=3):
    return (date.today() + timedelta(days=days)).isoformat()


def test_markdown_is_stripped_but_drug_text_kept():
    assert strip_markdown("**Dolo 650** after food") == "Dolo 650 after food"
    assert strip_markdown("- **Warning:** fever") == "Warning: fever"
    assert strip_markdown("Metformin 500 mg") == "Metformin 500 mg"
    assert clean_fields({"drug": "**Aspirin**", "times": ["08:00"], "n": 2}) == {"drug": "Aspirin", "times": ["08:00"], "n": 2}


def test_doctor_creates_reschedules_and_cancels_a_follow_up(client, world, outbox):
    doc = _doctor(client, world, outbox)
    r = client.post("/doctor/patient/TST9001/appointments", headers=bearer(doc),
                    json={"day": _future(), "time": "11:00", "note": "Bring sugar chart"})
    assert r.status_code == 201, r.text
    tid = r.json()["task_id"]
    appts = client.get("/doctor/patient/TST9001/appointments", headers=bearer(doc)).json()
    assert any(a["task_id"] == tid and a["added_by_doctor"] and a["note"] == "Bring sugar chart" for a in appts)

    r = client.patch(f"/doctor/appointments/{tid}", headers=bearer(doc), json={"day": _future(5), "time": "15:30"})
    assert r.status_code == 200 and r.json()["time"] == "15:30"

    assert client.delete(f"/doctor/appointments/{tid}", headers=bearer(doc)).status_code == 200
    appts = client.get("/doctor/patient/TST9001/appointments", headers=bearer(doc)).json()
    assert all(a["task_id"] != tid for a in appts)
    with pool.connection() as conn:
        actions = [r["action"] for r in conn.execute(
            "select action from audit_log where patient_id = 'TST9001' and action like 'appointment.%%' order by id").fetchall()]
    assert actions == ["appointment.create", "appointment.reschedule", "appointment.cancel"]


def test_past_time_is_refused(client, world, outbox):
    doc = _doctor(client, world, outbox)
    r = client.post("/doctor/patient/TST9001/appointments", headers=bearer(doc),
                    json={"day": (date.today() - timedelta(days=1)).isoformat(), "time": "10:00"})
    assert r.status_code == 422


def test_another_doctor_cannot_touch_my_patient(client, world, outbox):
    pw_hash = bcrypt.hashpw(world["staff_password"].encode(), bcrypt.gensalt(rounds=4)).decode()
    with pool.connection() as conn:
        conn.execute("insert into doctors (id, name, specialty, password_hash, phone) values "
                     "('TSTD2', 'Dr. Other', 'Cardiology', %s, '915550000303')", (pw_hash,))
    mine = _doctor(client, world, outbox)
    tid = client.post("/doctor/patient/TST9001/appointments", headers=bearer(mine),
                      json={"day": _future(), "time": "10:00"}).json()["task_id"]
    other = staff_login(client, "doctor", "TSTD2", world["staff_password"], outbox, "915550000303")
    assert client.get("/doctor/patient/TST9001/contact", headers=bearer(other)).status_code == 404
    assert client.delete(f"/doctor/appointments/{tid}", headers=bearer(other)).status_code == 404
    assert client.post("/doctor/reminders", headers=bearer(other),
                       json={"text": "x", "patient_id": "TST9001"}).status_code == 404


def test_call_patient_numbers_are_audited(client, world, outbox):
    doc = _doctor(client, world, outbox)
    with pool.connection() as conn:
        conn.execute("update patients set phone = '915550000101' where id = 'TST9001'")
    r = client.get("/doctor/patient/TST9001/contact", headers=bearer(doc))
    assert r.status_code == 200 and r.json()["patient"]["phone"] == "915550000101"
    with pool.connection() as conn:
        assert conn.execute("select count(*) as n from audit_log where action = 'contact.view' "
                            "and patient_id = 'TST9001'").fetchone()["n"] == 1


def test_doctor_reminders(client, world, outbox):
    doc = _doctor(client, world, outbox)
    rid = client.post("/doctor/reminders", headers=bearer(doc),
                      json={"text": "Call about sugar levels", "patient_id": "TST9001"}).json()["id"]
    rows = client.get("/doctor/reminders", headers=bearer(doc)).json()
    assert rows[0]["id"] == rid and rows[0]["patient_name"] == "Test Patient One" and rows[0]["done_at"] is None
    assert client.patch(f"/doctor/reminders/{rid}", headers=bearer(doc), json={"done": True}).status_code == 200
    assert client.get("/doctor/reminders", headers=bearer(doc)).json()[0]["done_at"] is not None
    assert client.delete(f"/doctor/reminders/{rid}", headers=bearer(doc)).status_code == 200


def test_accuracy_number(client, world, admin):
    r = client.get("/mgmt/accuracy", headers=bearer(admin))
    assert r.status_code == 200
    body = r.json()
    assert body["plans"]["unchanged"] <= body["plans"]["approved"]
    assert body["items"]["unchanged"] <= body["items"]["total"]
