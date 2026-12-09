import re
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel

from app import storage
from app.auth import require_roles
from app.security import audit
from app.config import APPROVAL_WINDOW_HOURS
from app.db import get_conn
from app.schedule import TZ, build_tasks, first_follow_up, insert_tasks, tasks_for_item
from app.translate import translate_items

router = APIRouter(prefix="/doctor", tags=["doctor"])
doctor_only = require_roles("doctor")

# What a doctor may edit, per item type. source_quote is never editable.
EDITABLE = {
    "med": {"drug", "form", "dose", "frequency", "times", "duration_days", "food"},
    "appointment": {"with", "specialty", "resolved_date", "provider_name", "provider_address"},
    "test": {"name", "resolved_date"},
    "referral": {"specialty", "to", "resolved_date"},
    "care": {"category", "text"},
    "warning": {"text"},
}
TYPE_ORDER = "array_position(array['med','appointment','test','referral','care','warning'], i.type)"

# The current (latest) approval of each doc decides which doctor owns it.
LATEST_APPROVAL = """left join lateral (
    select * from approvals where doc_id = d.id order by assigned_at desc limit 1
) a on true"""


def _is_overdue(row: dict) -> bool:
    if row.get("status") != "pending_review" or row.get("approved_at") or not row.get("assigned_at"):
        return False
    window = timedelta(hours=APPROVAL_WINDOW_HOURS)
    return bool(row.get("overdue")) or datetime.now(timezone.utc) - row["assigned_at"] > window


def _current_doc(conn, patient_id: str, doctor_id: str) -> dict:
    """Latest reviewable doc for this patient, only if this doctor owns its approval."""
    doc = conn.execute(
        f"""select d.*, a.id as approval_id, a.doctor_id, a.assigned_at, a.approved_at
            from discharge_docs d {LATEST_APPROVAL}
            where d.patient_id = %s and d.status in ('pending_review', 'approved')
            order by d.uploaded_at desc limit 1""",
        (patient_id.upper(),),
    ).fetchone()
    if not doc or doc["doctor_id"] != doctor_id:
        raise HTTPException(404, "No plan for this patient")
    return doc


def _items(conn, doc_id) -> list[dict]:
    return conn.execute(
        f"select * from plan_items i where i.doc_id = %s order by {TYPE_ORDER}, i.id", (doc_id,)
    ).fetchall()


def _item_out(i: dict) -> dict:
    return {
        "id": str(i["id"]),
        "type": i["type"],
        "fields": i["fields"],
        "source_quote": i["source_quote"],
        "needs_review": i["needs_review"],
        "review_reason": i["review_reason"],
        "removed": i["removed"],
    }


@router.get("/patients")
def patients(user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    rows = conn.execute(
        f"""select p.id, p.name, d.id as doc_id, d.status, d.discharge_date,
                   a.doctor_id, a.assigned_at, a.approved_at, a.overdue,
                   (select count(*) from plan_items i
                     where i.doc_id = d.id and i.needs_review and not i.removed) as needs_review_count
            from patients p
            left join lateral (
                select * from discharge_docs where patient_id = p.id order by uploaded_at desc limit 1
            ) d on true
            {LATEST_APPROVAL}
            where p.assigned_doctor_id = %(me)s or a.doctor_id = %(me)s
            order by a.assigned_at nulls last, p.id""",
        {"me": user["sub"]},
    ).fetchall()
    return [
        {
            "patient_id": r["id"],
            "name": r["name"],
            "status": r["status"] or "none",
            "discharge_date": r["discharge_date"],
            "assigned_at": r["assigned_at"],
            "approved_at": r["approved_at"],
            "needs_review_count": r["needs_review_count"] or 0,
            "overdue": _is_overdue(r),
        }
        for r in rows
    ]


@router.get("/patient/{patient_id}/discharge")
def discharge(patient_id: str, user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    doc = _current_doc(conn, patient_id, user["sub"])
    audit(conn, user, "discharge.view", target_type="doc", target_id=doc["id"], patient_id=doc["patient_id"])
    return {
        "doc_id": str(doc["id"]),
        "file_type": doc["file_type"],
        "file_url": storage.signed_url(doc["file_path"]),
        "raw_text": doc["raw_text"],
        "discharge_date": doc["discharge_date"],
    }


@router.get("/patient/{patient_id}/plan")
def plan(patient_id: str, user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    doc = _current_doc(conn, patient_id, user["sub"])
    items = _items(conn, doc["id"])
    audit(conn, user, "plan.view", target_type="doc", target_id=doc["id"], patient_id=doc["patient_id"])
    return {
        "doc_id": str(doc["id"]),
        "status": doc["status"],
        "discharge_date": doc["discharge_date"],
        "approved_at": doc["approved_at"],
        "needs_review_count": sum(i["needs_review"] and not i["removed"] for i in items),
        "items": [_item_out(i) for i in items],
    }


# Only allowed type change: a care line that is really a visit ("Suture removal after 12 days").
TYPE_CHANGES = {("care", "appointment")}


class ItemPatch(BaseModel):
    type: str | None = None
    fields: dict | None = None
    removed: bool | None = None
    reviewed: bool | None = None  # "Mark reviewed": accept as-is


def _clean_fields(item_type: str, patch: dict) -> dict:
    unknown = set(patch) - EDITABLE[item_type]
    if unknown:
        raise HTTPException(422, f"Cannot edit: {', '.join(sorted(unknown))}")
    out = {}
    for key, value in patch.items():
        if key == "times":
            if not isinstance(value, list):
                raise HTTPException(422, "times must be a list like ['08:00', '20:00']")
            times = []
            for t in value:
                m = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", str(t).strip())
                if not m:
                    raise HTTPException(422, f"Invalid time: {t} (use HH:MM, 24-hour)")
                times.append(f"{int(m.group(1)):02d}:{m.group(2)}")
            out[key] = sorted(set(times))
        elif key == "duration_days":
            if value in (None, ""):
                out[key] = None
            elif isinstance(value, int) and 1 <= value <= 365:
                out[key] = value
            else:
                raise HTTPException(422, "duration_days must be a whole number from 1 to 365")
        elif key == "resolved_date":
            if value in (None, ""):
                out[key] = None
            else:
                try:
                    out[key] = date.fromisoformat(str(value)).isoformat()
                except ValueError:
                    raise HTTPException(422, "resolved_date must be YYYY-MM-DD")
        else:
            text = str(value).strip() if value is not None else ""
            out[key] = text or None
    return out


def _lock_plan(conn, doc: dict, doctor_id: str) -> dict:
    """Lock this plan's current approval row. Edit, Approve and Reassign all take this lock first,
    so they run one at a time per plan (no edit slipping in mid-approve, no deadlocks). Returns the
    approval row re-read under the lock, plus the document's current status."""
    approval = conn.execute(
        "select * from approvals where id = %s for update", (doc["approval_id"],)
    ).fetchone()
    latest = conn.execute(
        "select id from approvals where doc_id = %s order by assigned_at desc limit 1", (doc["id"],)
    ).fetchone()
    if latest["id"] != approval["id"] or approval["doctor_id"] != doctor_id:
        raise HTTPException(409, "This plan was reassigned to another doctor")
    status = conn.execute("select status from discharge_docs where id = %s", (doc["id"],)).fetchone()["status"]
    return {**approval, "doc_status": status}


@router.patch("/patient/{patient_id}/plan/{item_id}")
def edit_item(patient_id: str, item_id: str, body: ItemPatch,
              user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    doc = _current_doc(conn, patient_id, user["sub"])
    locked = _lock_plan(conn, doc, user["sub"])
    doc = {**doc, "status": locked["doc_status"]}  # fresh: an approve may have finished meanwhile
    item = conn.execute(
        "select * from plan_items where id::text = %s and doc_id = %s for update", (item_id, doc["id"])
    ).fetchone()
    if not item:
        raise HTTPException(404, "Plan item not found")
    before = {"type": item["type"], "fields": item["fields"], "removed": item["removed"],
              "needs_review": item["needs_review"]}

    item_type, fields = item["type"], dict(item["fields"])
    if body.type and body.type != item_type:
        if (item_type, body.type) not in TYPE_CHANGES:
            raise HTTPException(422, f"Cannot change {item_type} to {body.type}")
        item_type, fields = body.type, {"with": fields.get("text")}
    if body.fields:
        fields.update(_clean_fields(item_type, body.fields))
    removed = item["removed"] if body.removed is None else body.removed
    # Doctor looked at it: an edit, a removal or "mark reviewed" clears the flag.
    cleared = bool(body.fields) or body.reviewed is True or body.removed is True
    needs_review = False if cleared else item["needs_review"]

    item = conn.execute(
        """update plan_items set type = %s, fields = %s, removed = %s, needs_review = %s,
                  updated_at = now()
           where id = %s returning *""",
        (item_type, Jsonb(fields), removed, needs_review, item["id"]),
    ).fetchone()
    # History: the AI's original value is never lost.
    conn.execute(
        "insert into plan_item_edits (item_id, doctor_id, before, after) values (%s, %s, %s, %s)",
        (item["id"], user["sub"], Jsonb(before), Jsonb({"type": item["type"], "fields": item["fields"],
                                                       "removed": item["removed"], "needs_review": item["needs_review"]})),
    )

    audit(conn, user, "plan.edit", target_type="plan_item", target_id=item["id"], patient_id=doc["patient_id"])

    if doc["status"] == "approved":  # replace this item's future reminders
        now = datetime.now(TZ)
        conn.execute(
            "delete from tasks where plan_item_id = %s and status = 'pending' and scheduled_at > %s",
            (item["id"], now),
        )
        follow_up = first_follow_up(_items(conn, doc["id"]), now.date())
        insert_tasks(conn, tasks_for_item(item, doc["discharge_date"], follow_up, now))
        translate_items(conn, [item])  # retranslate only the edited item

    return _item_out(item)


@router.post("/patient/{patient_id}/approve")
def approve(patient_id: str, user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    """All-or-nothing: status, tasks and translations commit together in this request's one
    transaction, or none do. The approval row is locked, so a double tap (or a reassign racing
    this approve) waits, then sees the outcome and gets a 409 instead of creating duplicates."""
    doc = _current_doc(conn, patient_id, user["sub"])
    approval = _lock_plan(conn, doc, user["sub"])  # also rejects a plan reassigned meanwhile
    if approval["approved_at"] or approval["doc_status"] == "approved":
        raise HTTPException(409, "Plan is already approved")

    # Read the items under lock, so the tasks are built from exactly what gets approved.
    items = conn.execute(
        f"select * from plan_items i where i.doc_id = %s order by {TYPE_ORDER}, i.id for update", (doc["id"],)
    ).fetchall()
    open_items = [i for i in items if i["needs_review"] and not i["removed"]]
    if open_items:
        raise HTTPException(409, {
            "message": "Clear every Needs Review item before approving",
            "items": [{"id": str(i["id"]), "type": i["type"], "review_reason": i["review_reason"]}
                      for i in open_items],
        })

    now = datetime.now(TZ)
    rows = build_tasks(items, doc["discharge_date"], now)
    if not conn.execute(
        "update approvals set approved_at = %s where id = %s and approved_at is null returning id",
        (now, approval["id"]),
    ).fetchone():
        raise HTTPException(409, "Plan is already approved")
    conn.execute(
        "update discharge_docs set status = 'approved' where id = %s and status = 'pending_review'", (doc["id"],)
    )
    conn.execute(
        "update doctors set active_load = greatest(active_load - 1, 0) where id = %s", (user["sub"],)
    )
    insert_tasks(conn, rows)  # on conflict do nothing: never duplicates
    translate_items(conn, items)  # EN / TA / HI generated once, stored in the same transaction
    audit(conn, user, "plan.approve", target_type="doc", target_id=doc["id"], patient_id=doc["patient_id"],
          detail={"tasks": len(rows)})
    return {"status": "approved", "approved_at": now, "tasks_created": len(rows)}


@router.get("/calendar")
def calendar(user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    rows = conn.execute(
        f"""select t.id, t.scheduled_at, i.fields, p.id as patient_id, p.name as patient_name
            from tasks t
            join plan_items i on i.id = t.plan_item_id
            join discharge_docs d on d.id = i.doc_id
            join patients p on p.id = d.patient_id
            {LATEST_APPROVAL}
            where a.doctor_id = %s and a.approved_at is not null
              and i.type = 'appointment' and not i.removed
            order by t.scheduled_at""",
        (user["sub"],),
    ).fetchall()
    return [
        {
            "task_id": str(r["id"]),
            "date": r["scheduled_at"].astimezone(TZ).date(),
            "patient_id": r["patient_id"],
            "patient_name": r["patient_name"],
            "with": r["fields"].get("with"),
            "specialty": r["fields"].get("specialty"),
        }
        for r in rows
    ]


# ---------------------------------------------------------------- V2: appointments, reminders, contact

APPT_TEXT = {
    "en": "Follow-up visit with {doc}",
    "ta": "{doc} உடன் பின்தொடர் சந்திப்பு",
    "hi": "{doc} के साथ फ़ॉलो-अप मुलाक़ात",
}


def _owned_approved_doc(conn, patient_id: str, doctor_id: str) -> dict:
    """The patient's approved plan, only if this doctor owns it."""
    doc = _current_doc(conn, patient_id, doctor_id)
    if doc["status"] != "approved":
        raise HTTPException(409, "Approve the plan before managing appointments")
    return doc


def _appt_out(r: dict) -> dict:
    local = r["scheduled_at"].astimezone(TZ)
    return {"task_id": str(r["task_id"]), "item_id": str(r["item_id"]), "type": r["type"],
            "date": local.date().isoformat(), "time": local.strftime("%H:%M"), "status": r["status"],
            "with": r["fields"].get("with") or r["fields"].get("name") or "", "note": r["fields"].get("note"),
            "added_by_doctor": bool(r["fields"].get("added_by_doctor"))}


@router.get("/patient/{patient_id}/appointments")
def list_appointments(patient_id: str, user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    doc = _current_doc(conn, patient_id, user["sub"])
    rows = conn.execute(
        """select t.id as task_id, t.scheduled_at, t.status, i.id as item_id, i.type, i.fields
           from tasks t join plan_items i on i.id = t.plan_item_id
           where i.doc_id = %s and not i.removed and i.type in ('appointment', 'test', 'referral')
           order by t.scheduled_at""", (doc["id"],)).fetchall()
    return [_appt_out(r) for r in rows]


class ApptIn(BaseModel):
    day: date
    time: str = "10:00"
    note: str | None = None


def _when(body: ApptIn) -> datetime:
    if not re.fullmatch(r"\d{2}:\d{2}", body.time):
        raise HTTPException(422, "time must be HH:MM")
    at = datetime.combine(body.day, datetime.strptime(body.time, "%H:%M").time(), TZ)
    if at <= datetime.now(TZ):
        raise HTTPException(422, "Pick a time in the future")
    return at


@router.post("/patient/{patient_id}/appointments", status_code=201)
def create_appointment(patient_id: str, body: ApptIn, user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    """New follow-up with this doctor. Doctor-made, so it reaches the patient at once (no AI involved)."""
    doc = _owned_approved_doc(conn, patient_id, user["sub"])
    at = _when(body)
    d = conn.execute("select name, specialty from doctors where id = %s", (user["sub"],)).fetchone()
    note = (body.note or "").strip()[:200] or None
    fields = {"with": f"{d['name']}, {d['specialty']} OPD", "specialty": d["specialty"], "provider_name": d["name"],
              "date": at.date().isoformat(), "time": body.time, "note": note, "added_by_doctor": True}
    item = conn.execute(
        """insert into plan_items (doc_id, type, fields, source_quote, text_en, text_ta, text_hi, translated_at)
           values (%s, 'appointment', %s, %s, %s, %s, %s, now()) returning *""",
        (doc["id"], Jsonb(fields), f"Added by {d['name']} on {datetime.now(TZ).date().isoformat()}",
         *(APPT_TEXT[l].format(doc=d["name"]) for l in ("en", "ta", "hi"))),
    ).fetchone()
    task = conn.execute("insert into tasks (plan_item_id, scheduled_at) values (%s, %s) returning id",
                        (item["id"], at)).fetchone()
    audit(conn, user, "appointment.create", target_type="task", target_id=task["id"], patient_id=doc["patient_id"],
          detail={"at": at.isoformat()})
    return {"task_id": str(task["id"]), "date": at.date().isoformat(), "time": body.time}


def _owned_task(conn, task_id: str, doctor_id: str) -> dict:
    t = conn.execute(
        """select t.*, i.type, i.fields, i.id as item_id, d.patient_id, d.id as doc_id
           from tasks t join plan_items i on i.id = t.plan_item_id join discharge_docs d on d.id = i.doc_id
           where t.id::text = %s and not i.removed and i.type in ('appointment', 'test', 'referral')""",
        (task_id,)).fetchone()
    if not t:
        raise HTTPException(404, "Appointment not found")
    _current_doc(conn, t["patient_id"], doctor_id)  # 404 unless this doctor owns the plan
    return t


@router.patch("/appointments/{task_id}")
def reschedule_appointment(task_id: str, body: ApptIn, user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    t = _owned_task(conn, task_id, user["sub"])
    if t["status"] != "pending":
        raise HTTPException(409, "Only upcoming appointments can be moved")
    at = _when(body)
    fields = {**t["fields"], "date": at.date().isoformat(), "time": body.time, "resolved_date": at.date().isoformat()}
    if body.note is not None:
        fields["note"] = body.note.strip()[:200] or None
    conn.execute("update tasks set scheduled_at = %s where id = %s", (at, t["id"]))
    conn.execute("update plan_items set fields = %s, updated_at = now() where id = %s", (Jsonb(fields), t["item_id"]))
    audit(conn, user, "appointment.reschedule", target_type="task", target_id=t["id"], patient_id=t["patient_id"],
          detail={"from": t["scheduled_at"].isoformat(), "to": at.isoformat()})
    return {"task_id": task_id, "date": at.date().isoformat(), "time": body.time}


@router.delete("/appointments/{task_id}")
def cancel_appointment(task_id: str, user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    """Cancel: the item is marked removed (kept for the record) and its pending reminder deleted."""
    t = _owned_task(conn, task_id, user["sub"])
    conn.execute("update plan_items set removed = true, updated_at = now() where id = %s", (t["item_id"],))
    conn.execute("delete from tasks where plan_item_id = %s and status = 'pending'", (t["item_id"],))
    audit(conn, user, "appointment.cancel", target_type="task", target_id=t["id"], patient_id=t["patient_id"])
    return {"ok": True}


@router.get("/patient/{patient_id}/contact")
def patient_contact(patient_id: str, user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    """Numbers for the 'Call patient' button: the patient and their family. Every look-up is audited."""
    doc = _current_doc(conn, patient_id, user["sub"])
    p = conn.execute("select name, phone from patients where id = %s", (doc["patient_id"],)).fetchone()
    family = conn.execute("select name, phone from family_members where patient_id = %s order by created_at",
                          (doc["patient_id"],)).fetchall()
    audit(conn, user, "contact.view", target_type="patient", target_id=doc["patient_id"], patient_id=doc["patient_id"])
    return {"patient": {"name": p["name"], "phone": p["phone"]},
            "family": [{"name": f["name"], "phone": f["phone"]} for f in family]}


class ReminderIn(BaseModel):
    text: str
    due_at: datetime | None = None
    patient_id: str | None = None


@router.get("/reminders")
def list_reminders(user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    """Open reminders first (by due time), then the last 20 done."""
    rows = conn.execute(
        """(select r.*, p.name as patient_name from doctor_reminders r left join patients p on p.id = r.patient_id
            where r.doctor_id = %s and r.done_at is null order by r.due_at nulls last, r.created_at)
           union all
           (select r.*, p.name as patient_name from doctor_reminders r left join patients p on p.id = r.patient_id
            where r.doctor_id = %s and r.done_at is not null order by r.done_at desc limit 20)""",
        (user["sub"], user["sub"])).fetchall()
    return [{**r, "id": str(r["id"])} for r in rows]


@router.post("/reminders", status_code=201)
def add_reminder(body: ReminderIn, user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    text = " ".join(body.text.split())[:300]
    if not text:
        raise HTTPException(422, "Write the reminder")
    pid = body.patient_id.upper() if body.patient_id else None
    if pid:
        _current_doc(conn, pid, user["sub"])  # only your own patients
    r = conn.execute("insert into doctor_reminders (doctor_id, patient_id, text, due_at) values (%s, %s, %s, %s) "
                     "returning id", (user["sub"], pid, text, body.due_at)).fetchone()
    return {"id": str(r["id"])}


class ReminderDone(BaseModel):
    done: bool = True


@router.patch("/reminders/{rid}")
def toggle_reminder(rid: str, body: ReminderDone, user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    if not conn.execute("update doctor_reminders set done_at = %s where id::text = %s and doctor_id = %s returning id",
                        (datetime.now(TZ) if body.done else None, rid, user["sub"])).fetchone():
        raise HTTPException(404, "Reminder not found")
    return {"ok": True}


@router.delete("/reminders/{rid}")
def delete_reminder(rid: str, user: dict = Depends(doctor_only), conn=Depends(get_conn)):
    if not conn.execute("delete from doctor_reminders where id::text = %s and doctor_id = %s returning id",
                        (rid, user["sub"])).fetchone():
        raise HTTPException(404, "Reminder not found")
    return {"ok": True}
