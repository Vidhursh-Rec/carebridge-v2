from datetime import datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException

from app.auth import require_roles
from app.config import EMERGENCY_NUMBER
from app.db import get_conn
from app.messages import message
from app.notify import missed_message
from app.plan_view import TASK_SELECT, approved_doc, task_out, tasks_out
from app.schedule import TZ

# V2: patients have no upload path. The hospital desk uploads (app/routes/desk.py).
router = APIRouter(prefix="/patient", tags=["patient"])

def _latest_doc(conn, patient_id: str):
    return conn.execute(
        "select * from discharge_docs where patient_id = %s order by uploaded_at desc limit 1",
        (patient_id,),
    ).fetchone()


def _language(conn, user: dict) -> str:
    if user["role"] == "patient":
        row = conn.execute("select language from patients where id = %s", (user["sub"],)).fetchone()
    else:
        row = conn.execute("select language from family_members where id = %s", (user["sub"],)).fetchone()
    return row["language"] if row else "en"


def _error(status: int, code: str, language: str):
    raise HTTPException(status, {"code": code, "message": message(code, language)})


@router.get("/status")
def status(
    user: dict = Depends(require_roles("patient", "family")),
    conn=Depends(get_conn),
):
    """Status only — never plan content."""
    doc = _latest_doc(conn, user["patient_id"])
    if not doc:
        return {"status": "none"}
    return {"status": doc["status"], "doc_id": str(doc["id"]), "uploaded_at": doc["uploaded_at"]}


@router.get("/home")
def home(user: dict = Depends(require_roles("patient", "family")), conn=Depends(get_conn)):
    """Home tab: status banner + pinned warning signs (approved plans only)."""
    latest = _latest_doc(conn, user["patient_id"])
    doc = approved_doc(conn, user["patient_id"])
    out = {"status": latest["status"] if latest else "none", "emergency_number": EMERGENCY_NUMBER,
           "warnings": [], "missed_count": 0}
    if not doc:
        return out
    out["warnings"] = [
        {"id": str(r["id"]), "text": r["fields"].get("text") or r["source_quote"],
         "text_ta": r["text_ta"], "text_hi": r["text_hi"]}
        for r in conn.execute(
            # same order as in the discharge summary
            """select * from plan_items where doc_id = %s and type = 'warning' and not removed
               order by strpos(%s, source_quote), id""",
            (doc["id"], doc["raw_text"] or ""),
        ).fetchall()
    ]
    out["missed_count"] = conn.execute(
        f"select count(*) as n from ({TASK_SELECT}) x where x.status = 'missed'", (doc["id"],)
    ).fetchone()["n"]
    return out


@router.get("/reminders/today")
def reminders_today(user: dict = Depends(require_roles("patient", "family")), conn=Depends(get_conn)):
    """Today's tasks; the app groups them Morning / Afternoon / Night."""
    today = datetime.now(TZ).date()
    out = {"date": today.isoformat(), "can_mark": True, "can_add_photo": user["role"] == "family", "tasks": []}
    doc = approved_doc(conn, user["patient_id"])
    if not doc:
        return out
    start = datetime.combine(today, time(0), TZ)
    rows = conn.execute(
        f"{TASK_SELECT} and t.scheduled_at >= %s and t.scheduled_at < %s order by t.scheduled_at",
        (doc["id"], start, start + timedelta(days=1)),
    ).fetchall()
    out["tasks"] = tasks_out(rows)
    return out


@router.get("/day")
def day(date: str, user: dict = Depends(require_roles("patient", "family")), conn=Depends(get_conn)):
    """Everything on one day (doses + appointments/tests), for the home timeline. Only today can be marked."""
    try:
        d = datetime.fromisoformat(date).date()
    except ValueError:
        raise HTTPException(422, "date must be YYYY-MM-DD")
    today = datetime.now(TZ).date()
    out = {"date": d.isoformat(), "is_today": d == today, "can_add_photo": user["role"] == "family", "tasks": []}
    doc = approved_doc(conn, user["patient_id"])
    if not doc:
        return out
    start = datetime.combine(d, time(0), TZ)
    rows = conn.execute(
        f"{TASK_SELECT} and t.scheduled_at >= %s and t.scheduled_at < %s order by t.scheduled_at",
        (doc["id"], start, start + timedelta(days=1)),
    ).fetchall()
    out["tasks"] = tasks_out(rows)
    return out


@router.get("/calendar")
def calendar(user: dict = Depends(require_roles("patient", "family")), conn=Depends(get_conn)):
    """Appointments / tests / referrals as events, plus how many doses fall on each day."""
    doc = approved_doc(conn, user["patient_id"])
    if not doc:
        return {"events": [], "doses_per_day": {}}
    rows = conn.execute(f"{TASK_SELECT} order by t.scheduled_at", (doc["id"],)).fetchall()
    events, doses = [], {}
    for r, t in zip(rows, tasks_out(rows)):
        if r["type"] == "med":
            doses[t["date"]] = doses.get(t["date"], 0) + 1
        else:
            events.append(t)
    return {"events": events, "doses_per_day": doses}


@router.get("/missed")
def missed(user: dict = Depends(require_roles("patient", "family")), conn=Depends(get_conn)):
    """Missed doses of the last 2 days, with the same fixed alert text as the push.
    The app uses this for in-app alerts when push isn't available on the device."""
    doc = approved_doc(conn, user["patient_id"])
    if not doc:
        return []
    language = _language(conn, user)
    patient = conn.execute("select name from patients where id = %s", (user["patient_id"],)).fetchone()
    rows = conn.execute(
        f"{TASK_SELECT} and t.status = 'missed' and i.type = 'med' and t.scheduled_at > %s order by t.scheduled_at desc",
        (doc["id"], datetime.now(TZ) - timedelta(days=2)),
    ).fetchall()
    out = []
    for r in rows:
        t = task_out(r)
        title, body = missed_message(language, t["slot"], t["title"], t["time"], patient["name"])
        out.append({"id": t["id"], "title": title, "body": body})
    return out


@router.get("/upcoming")
def upcoming(user: dict = Depends(require_roles("patient")), conn=Depends(get_conn)):
    """Next 48 h of pending doses, for reminders the patient's phone schedules itself."""
    doc = approved_doc(conn, user["patient_id"])
    if not doc:
        return []
    now = datetime.now(TZ)
    rows = conn.execute(
        f"""{TASK_SELECT} and t.status = 'pending' and i.type = 'med'
            and t.scheduled_at > %s and t.scheduled_at < %s order by t.scheduled_at""",
        (doc["id"], now, now + timedelta(hours=48)),
    ).fetchall()
    return [{**task_out(r), "at": r["scheduled_at"].isoformat()} for r in rows]


@router.get("/rejection")
def rejection(
    user: dict = Depends(require_roles("patient", "family")),
    conn=Depends(get_conn),
):
    doc = _latest_doc(conn, user["patient_id"])
    if not doc or doc["status"] != "rejected":
        raise HTTPException(404, "No rejected upload")
    language = _language(conn, user)
    return {
        "code": doc["rejection_reason"],
        "message": message(doc["rejection_reason"], language),
        "language": language,
    }
