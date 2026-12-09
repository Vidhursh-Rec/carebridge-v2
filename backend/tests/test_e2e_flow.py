"""End-to-end: the whole V2 journey through the real API, in one test, no phone needed.

nurse registers + uploads  →  AI plan saved (simulated: the real save function, synthetic items)
→  doctor sees Needs Review, approval refused, clears it, approves  →  nurse prints the sheet (QR code)
→  patient claims with the code + phone + OTP + consent  →  patient invites family  →  family joins
→  family marks today's dose  →  patient undoes it  →  doctor adds, moves and cancels a visit
→  doctor's "call patient" numbers  →  returning logins by phone + OTP  →  logout ends access.

Groq is not called (translation is switched off, English is shown), Storage is not written.
"""
import time
from datetime import date, datetime, timedelta

from app.db import pool
from app.pipeline import run as pipeline
from app.schedule import TZ
from conftest import PHONE_DOCTOR, PHONE_FAMILY_A, PHONE_PATIENT, bearer, staff_login

PID = "TST9003"
SUMMARY = b"""DISCHARGE SUMMARY
Patient Name : Test Patient Three
Patient ID   : TST9003
1. Tab. Testamol 500 mg - twice daily at 8:00 AM and 8:00 PM for 5 days
Warning signs: fever above 101F
Review with Dr. Test after 1 week."""


def _save_ai_plan(doc_id: str) -> None:
    """What the AI pipeline would save. The dev server's upload worker may grab the queued doc first
    (it can't read the file, which we never stored), so claim it and retry a few times."""
    items = [
        {"type": "med", "fields": {"drug": "Testamol", "dose": "500 mg", "times": ["08:00", "20:00"],
                                   "frequency": "twice daily", "duration_days": 5},
         "source_quote": "Tab. Testamol 500 mg - twice daily at 8:00 AM and 8:00 PM for 5 days",
         "needs_review": False, "review_reason": None},
        {"type": "warning", "fields": {"text": "**Fever above 101F**"}, "source_quote": "fever above 101F",
         "needs_review": True, "review_reason": "Vague wording"},
    ]
    with pool.connection() as conn:
        patient = conn.execute("select * from patients where id = %s", (PID,)).fetchone()
    for _ in range(4):
        with pool.connection() as conn:
            conn.execute("update discharge_docs set status = 'processing', claimed_at = now(), rejection_reason = null "
                         "where id = %s", (doc_id,))
        pipeline._save_plan(doc_id, patient, date.today(), items)
        with pool.connection() as conn:
            if conn.execute("select status from discharge_docs where id = %s", (doc_id,)).fetchone()["status"] == "pending_review":
                return
        time.sleep(4)
    raise AssertionError("could not save the simulated plan")


def test_full_v2_journey(client, world, admin, outbox, monkeypatch):
    monkeypatch.setattr("app.storage.upload", lambda *a, **k: None)
    monkeypatch.setattr("app.translate._translate_batch", lambda batch, texts: None)  # no Groq: English shown

    # 1. Nurse registers the patient and uploads the summary
    r = client.post("/mgmt/discharge", headers=bearer(admin), files={"file": ("summary.txt", SUMMARY)}, data={
        "patient_id": PID, "name": "Test Patient Three", "age": "60", "sex": "F", "doctor_id": "TSTD1",
        "admitted_on": (date.today() - timedelta(days=5)).isoformat(), "discharged_on": date.today().isoformat(),
        "ward": "Test Ward", "diagnosis": "Test diagnosis"})
    assert r.status_code == 202, r.text
    doc_id = r.json()["doc_id"]

    # 2. The AI's plan is saved (markdown stripped on the way in)
    _save_ai_plan(doc_id)

    # 3. Doctor: Needs Review blocks approval until cleared
    doc = staff_login(client, "doctor", "TSTD1", world["staff_password"], outbox, PHONE_DOCTOR)
    plan = client.get(f"/doctor/patient/{PID}/plan", headers=bearer(doc)).json()
    assert plan["needs_review_count"] == 1
    warning = next(i for i in plan["items"] if i["type"] == "warning")
    assert warning["fields"]["text"] == "Fever above 101F"  # no ** reached the database
    assert client.post(f"/doctor/patient/{PID}/approve", headers=bearer(doc)).status_code == 409
    assert client.patch(f"/doctor/patient/{PID}/plan/{warning['id']}", headers=bearer(doc),
                        json={"reviewed": True}).status_code == 200
    r = client.post(f"/doctor/patient/{PID}/approve", headers=bearer(doc))
    assert r.status_code == 200, r.text

    # 4. Nurse prints the sheet: medicines appear only now, with a fresh QR code
    sheet = client.post(f"/mgmt/patient/{PID}/sheet", headers=bearer(admin)).json()
    assert sheet["plan"]["meds"][0]["drug"] == "Testamol 500 mg"
    code = sheet["login"]["code"]

    # 5. Patient claims: code + phone → OTP + consent
    assert client.post("/auth/patient/claim", json={"code": code, "phone": PHONE_PATIENT}).status_code == 200
    r = client.post("/auth/patient/claim/verify", json={"code": code, "phone": PHONE_PATIENT,
                                                        "otp": outbox.codes[PHONE_PATIENT], "consent": True})
    assert r.status_code == 200, r.text
    patient = r.json()

    # Make sure there is a dose today to mark (the plan only schedules future times)
    with pool.connection() as conn:
        item = conn.execute("select id from plan_items where doc_id = %s and type = 'med'", (doc_id,)).fetchone()
        conn.execute("insert into tasks (plan_item_id, scheduled_at, slot) values (%s, %s, 'morning') "
                     "on conflict do nothing", (item["id"], datetime.now(TZ).replace(hour=0, minute=30)))
    today = client.get(f"/patient/day?date={date.today().isoformat()}", headers=bearer(patient)).json()
    dose = next(t for t in today["tasks"] if t["type"] == "med")

    # 6. Patient invites family; family joins with the invite code + its own phone
    inv = client.post("/family/invites", headers=bearer(patient)).json()
    assert "/l/join/" in inv["link"] or "join" in inv["link"]
    assert client.post("/auth/family/join", json={"code": inv["code"], "name": "Test Son",
                                                  "phone": PHONE_FAMILY_A}).status_code == 200
    r = client.post("/auth/family/join/verify", json={"code": inv["code"], "name": "Test Son", "phone": PHONE_FAMILY_A,
                                                      "otp": outbox.codes[PHONE_FAMILY_A], "consent": True})
    assert r.status_code == 200, r.text
    family = r.json()

    # 7. Family marks the dose (signed); the patient can undo anyone's mark
    r = client.patch(f"/task/{dose['id']}/done", headers=bearer(family), json={"done": True})
    assert r.status_code == 200 and r.json()["marked_by"] == "Test Son"
    seen = client.get(f"/patient/day?date={date.today().isoformat()}", headers=bearer(patient)).json()
    assert next(t for t in seen["tasks"] if t["id"] == dose["id"])["marked_by"] == "Test Son"
    assert client.patch(f"/task/{dose['id']}/done", headers=bearer(patient), json={"done": False}).status_code == 200

    # 8. Doctor adds, moves and cancels a visit; the patient sees it while it exists
    day = (date.today() + timedelta(days=4)).isoformat()
    tid = client.post(f"/doctor/patient/{PID}/appointments", headers=bearer(doc),
                      json={"day": day, "time": "10:00", "note": "Bring the sheet"}).json()["task_id"]
    assert any(e["id"] == tid for e in client.get("/patient/calendar", headers=bearer(patient)).json()["events"])
    assert client.patch(f"/doctor/appointments/{tid}", headers=bearer(doc), json={"day": day, "time": "15:00"}).status_code == 200
    assert client.delete(f"/doctor/appointments/{tid}", headers=bearer(doc)).status_code == 200
    assert all(e["id"] != tid for e in client.get("/patient/calendar", headers=bearer(patient)).json()["events"])

    # 9. Doctor's "call patient" shows the patient's and the family's numbers
    contact = client.get(f"/doctor/patient/{PID}/contact", headers=bearer(doc)).json()
    assert contact["patient"]["phone"] == PHONE_PATIENT and contact["family"][0]["phone"] == PHONE_FAMILY_A

    # 10. Returning logins: phone + OTP for patient and family
    for role, phone in (("patient", PHONE_PATIENT), ("family", PHONE_FAMILY_A)):
        assert client.post("/auth/otp/request", json={"role": role, "phone": phone}).status_code == 200
        r = client.post("/auth/otp/verify", json={"role": role, "phone": phone, "otp": outbox.codes[phone]})
        assert r.status_code == 200 and r.json()["patient_id"] == PID

    # 11. Logout ends access at once
    assert client.post("/auth/logout", headers=bearer(family)).status_code == 200
    assert client.get("/patient/home", headers=bearer(family)).status_code == 401

    # 12. Everything sensitive left a trail
    with pool.connection() as conn:
        actions = {r["action"] for r in conn.execute("select action from audit_log where patient_id = %s", (PID,)).fetchall()}
    assert {"desk.upload", "plan.approve", "sheet.print", "claim.ok", "family.join", "dose.mark", "dose.undo",
            "appointment.create", "appointment.cancel", "contact.view"} <= actions
