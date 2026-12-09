"""Hospital discharge desk (management console): one linked flow.

1. Register the patient (bio-data) and upload the discharge summary. Only hospital staff upload;
   patients have no upload path. The AI reads it at once; the doctor gets it to approve.
2. Print the A4 discharge sheet: QR (secret key only, never medical data) top right, bio-data,
   and, once the doctor has approved, medicines, appointments/tests and warning signs.
   Every print issues a new key; the old sheet's code stops working.
"""
import re
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Literal

import segno
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile

from app import storage
from app.auth import require_roles
from app.config import CLAIM_LINK_BASE, EMERGENCY_NUMBER, HOSPITAL_ADDRESS, HOSPITAL_NAME, MAX_UPLOAD_MB
from app.db import get_conn
from app.filecheck import check_image, check_pdf, sniff
from app.med_text import drug_label, time12
from app.plan_view import approved_doc, item_title
from app.routes.doctor import TYPE_ORDER
from app.schedule import TZ
from app.security import audit, audit_now, client_ip, format_code, hash_secret, new_code

router = APIRouter(prefix="/mgmt", tags=["desk"])
admin_only = require_roles("management")

_EXT = {".pdf", ".png", ".jpg", ".jpeg", ".txt"}
_KIND = {"pdf": (".pdf", "pdf", "application/pdf"), "png": (".png", "image", "image/png"),
         "jpeg": (".jpg", "image", "image/jpeg"), "text": (".txt", "text", "text/plain; charset=utf-8")}
_ID = re.compile(r"^[A-Z0-9-]{3,20}$")


def _bad(msg: str, status: int = 422):
    raise HTTPException(status, {"code": "BAD_INPUT", "message": msg})


@router.post("/discharge", status_code=202)
def register_and_upload(
    request: Request,
    patient_id: str = Form(..., max_length=20),
    name: str = Form(..., max_length=80),
    age: int = Form(..., ge=0, le=130),
    sex: Literal["M", "F", "O"] = Form(...),
    doctor_id: str = Form(..., max_length=20),
    admitted_on: date = Form(...),
    discharged_on: date = Form(...),
    ward: str = Form("", max_length=40),
    diagnosis: str = Form("", max_length=300),
    language: Literal["en", "ta", "hi"] = Form("en"),
    file: UploadFile | None = File(None),
    text: str | None = Form(None),
    user: dict = Depends(admin_only),
    conn=Depends(get_conn),
):
    """Register (or update) the patient and queue their discharge summary for the AI + doctor."""
    pid = patient_id.strip().upper()
    if not _ID.fullmatch(pid):
        _bad("Patient ID: 3-20 letters, digits or '-'")
    name = " ".join(name.split())
    if not name or any(c in name for c in "<>{}"):
        _bad("Enter the patient's name")
    if discharged_on < admitted_on:
        _bad("Discharge date is before admission date")
    doc_row = conn.execute("select id, available from doctors where id = %s", (doctor_id.upper(),)).fetchone()
    if not doc_row:
        _bad("Unknown doctor")

    # The bytes decide the file type, never the name. Size capped while reading.
    if file is not None:
        if Path(file.filename or "").suffix.lower() not in _EXT:
            _bad("Upload a PDF, JPG, PNG or text file", 400)
        data = file.file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
        kind = sniff(data[:MAX_UPLOAD_MB * 1024 * 1024])
        if not data or len(data) > MAX_UPLOAD_MB * 1024 * 1024 or kind not in _KIND \
                or (kind == "pdf" and not check_pdf(data)) or (kind in ("png", "jpeg") and not check_image(data)):
            audit_now(user, "upload.refused", patient_id=pid, detail={"name": (file.filename or "")[:80], "kind": kind})
            _bad(f"File refused: must be a real PDF, JPG, PNG or text file under {MAX_UPLOAD_MB} MB", 400)
    elif text and text.strip():
        data, kind = text.encode("utf-8"), "text"
        if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
            _bad("Text too long", 400)
    else:
        _bad("Attach the discharge summary", 400)

    conn.execute(
        """insert into patients (id, name, assigned_doctor_id, language, age, sex, ward, admitted_on,
                                 discharged_on, diagnosis, registered_by)
           values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
           on conflict (id) do update set name = excluded.name, assigned_doctor_id = excluded.assigned_doctor_id,
             age = excluded.age, sex = excluded.sex, ward = excluded.ward, admitted_on = excluded.admitted_on,
             discharged_on = excluded.discharged_on, diagnosis = excluded.diagnosis""",
        (pid, name, doc_row["id"], language, age, sex, ward.strip() or None, admitted_on, discharged_on,
         diagnosis.strip() or None, user["sub"]),
    )
    latest = conn.execute("select status from discharge_docs where patient_id = %s order by uploaded_at desc limit 1",
                          (pid,)).fetchone()
    if latest and latest["status"] != "rejected":
        raise HTTPException(409, {"code": "ALREADY_UPLOADED",
                                  "message": "This patient already has a summary in progress or approved"})

    ext, file_type, content_type = _KIND[kind]
    doc_id = str(uuid.uuid4())
    path = f"{pid}/{doc_id}{ext}"
    storage.upload(path, data, content_type)
    conn.execute(
        "insert into discharge_docs (id, patient_id, file_path, file_type, uploaded_by) values (%s, %s, %s, %s, %s)",
        (doc_id, pid, path, file_type, user["sub"]),
    )
    audit(conn, user, "desk.upload", target_type="doc", target_id=doc_id, patient_id=pid, ip=client_ip(request))
    return {"patient_id": pid, "doc_id": doc_id, "status": "queued"}


# ---------------------------------------------------------------- the printed sheet

def _qr_svg(payload: str) -> str:
    """QR as inline SVG in the handbook's bottle ink on paper (crisp at any print size)."""
    return segno.make(payload, error="m").svg_inline(scale=4, border=2, dark="#0f2a24", light="#f4efe2")


def _times(f: dict) -> list[str]:
    return [time12(t) for t in sorted(f.get("times") or []) if re.fullmatch(r"\d{2}:\d{2}", str(t))]


def _iso(v) -> str | None:
    return v.isoformat() if isinstance(v, (date, datetime)) else (v or None)


def _plan(conn, patient_id: str) -> dict | None:
    """Only a doctor-approved plan is printed. Drug names and doses exactly as written."""
    doc = approved_doc(conn, patient_id)
    if not doc:
        return None
    items = conn.execute(
        f"select * from plan_items i where i.doc_id = %s and not i.removed order by {TYPE_ORDER}, i.id", (doc["id"],)
    ).fetchall()
    meds, visits, warnings = [], [], []
    for i in items:
        f = i["fields"]
        if i["type"] == "med":
            meds.append({"drug": drug_label(f), "times": _times(f), "food": f.get("food"),
                         "duration_days": f.get("duration_days"), "note": f.get("frequency")})
        elif i["type"] in ("appointment", "test", "referral"):
            visits.append({"type": i["type"], "title": item_title(i["type"], f), "date": f.get("date") or f.get("resolved_date"),
                           "time": f.get("time"), "where": f.get("where") or f.get("to")})
        elif i["type"] == "warning":
            warnings.append(f.get("text") or i["source_quote"])
    approved = conn.execute("select approved_at from approvals where doc_id = %s and approved_at is not null "
                            "order by approved_at desc limit 1", (doc["id"],)).fetchone()
    return {"meds": meds, "visits": sorted(visits, key=lambda v: v["date"] or "9999"), "warnings": warnings,
            "approved_at": approved["approved_at"] if approved else None}


@router.post("/patient/{patient_id}/sheet")
def print_sheet(patient_id: str, request: Request, user: dict = Depends(admin_only), conn=Depends(get_conn)):
    """Data for the A4 sheet, with a NEW QR key. Any earlier unused key (an older printed sheet) stops working."""
    pid = patient_id.upper()
    p = conn.execute(
        """select p.*, d.name as doctor_name, d.specialty as doctor_specialty
           from patients p join doctors d on d.id = p.assigned_doctor_id where p.id = %s""", (pid,)).fetchone()
    if not p:
        raise HTTPException(404, "Patient not found")
    latest = conn.execute("select status from discharge_docs where patient_id = %s order by uploaded_at desc limit 1",
                          (pid,)).fetchone()
    reprint = conn.execute("select count(*) as n from patient_keys where patient_id = %s and printed",
                           (pid,)).fetchone()["n"] > 0
    conn.execute("update patient_keys set revoked_at = now() where patient_id = %s and used_at is null "
                 "and revoked_at is null", (pid,))
    code = new_code()
    key_id = conn.execute(
        "insert into patient_keys (patient_id, token_hash, created_by, printed) values (%s, %s, %s, true) returning id",
        (pid, hash_secret(code), user["sub"]),
    ).fetchone()["id"]
    audit(conn, user, "sheet.print", target_type="patient_key", target_id=key_id, patient_id=pid,
          ip=client_ip(request), detail={"reprint": reprint})
    return {
        "hospital": {"name": HOSPITAL_NAME, "address": HOSPITAL_ADDRESS},
        "patient": {"id": p["id"], "name": p["name"], "age": p["age"], "sex": p["sex"], "ward": p["ward"],
                    "admitted_on": _iso(p["admitted_on"]), "discharged_on": _iso(p["discharged_on"]),
                    "diagnosis": p["diagnosis"], "language": p["language"]},
        "doctor": {"id": p["assigned_doctor_id"], "name": p["doctor_name"], "specialty": p["doctor_specialty"]},
        "status": latest["status"] if latest else "none",
        "plan": _plan(conn, pid),
        "login": {"code": format_code(code), "qr_svg": _qr_svg(CLAIM_LINK_BASE + code)},
        "emergency": ["112", EMERGENCY_NUMBER],
        "reprint": reprint,
        "printed_at": datetime.now(TZ).isoformat(timespec="minutes"),
        "printed_by": user["name"],
    }
