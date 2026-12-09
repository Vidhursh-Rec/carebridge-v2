"""Demo refresh for the current month (synthetic data only). Safe to run again.

    .venv/Scripts/python.exe scripts/demo_month.py

1. Clears old noise: missed / never-marked medicine doses from before today (completed history is kept).
2. Medicines: every approved plan gets its daily doses from today to the end of the month.
3. Appointments: each patient gets one follow-up with their own doctor this month (different dates),
   so patient and doctor calendars have commitments. Tagged {"demo": true}; added once per patient per month.
"""
import calendar
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import DATABASE_URL  # noqa: E402
from app.schedule import TZ, slot_for  # noqa: E402

TEXT = {
    "en": "Follow-up visit with {doc}",
    "ta": "{doc} உடன் பின்தொடர் சந்திப்பு",
    "hi": "{doc} के साथ फ़ॉलो-अप मुलाक़ात",
}
VISIT_TIMES = ["10:00", "11:30", "15:00", "16:30"]

now = datetime.now(TZ)
today = now.date()
last = date(today.year, today.month, calendar.monthrange(today.year, today.month)[1])

with psycopg.connect(DATABASE_URL, prepare_threshold=None, row_factory=dict_row) as conn:
    # 1. old missed / pending medicine doses
    cleared = conn.execute(
        """delete from tasks t using plan_items i
           where i.id = t.plan_item_id and i.type = 'med'
             and t.status in ('missed', 'pending') and t.scheduled_at < %s""",
        (datetime.combine(today, time(0), TZ),),
    ).rowcount

    docs = conn.execute(
        """select distinct on (d.patient_id) d.id, d.patient_id, p.assigned_doctor_id,
                  dr.name as doctor_name, dr.specialty
           from discharge_docs d join patients p on p.id = d.patient_id join doctors dr on dr.id = p.assigned_doctor_id
           where d.status = 'approved' and d.patient_id not like 'TST%%'
           order by d.patient_id, d.uploaded_at desc""").fetchall()

    doses = visits = 0
    for n, d in enumerate(docs):
        # 2. medicines: today -> end of month, future times only
        for item in conn.execute("select * from plan_items where doc_id = %s and type = 'med' and not removed",
                                 (d["id"],)).fetchall():
            times = [t for t in (item["fields"].get("times") or []) if isinstance(t, str) and len(t) == 5]
            day = today
            while day <= last:
                for t in times:
                    at = datetime.combine(day, time.fromisoformat(t), TZ)
                    if at > now:
                        doses += conn.execute(
                            """insert into tasks (plan_item_id, scheduled_at, slot) values (%s, %s, %s)
                               on conflict (plan_item_id, scheduled_at) do nothing""",
                            (item["id"], at, slot_for(at.time())),
                        ).rowcount
                day += timedelta(days=1)

        # 3. one follow-up this month with their own doctor
        month_key = today.strftime("%Y-%m")
        if conn.execute("""select 1 from plan_items where doc_id = %s and type = 'appointment'
                           and fields->>'demo_month' = %s""", (d["id"], month_key)).fetchone():
            continue
        span = max((last - today).days, 1)
        visit_day = today + timedelta(days=min(2 + n * 3, span))
        hhmm = VISIT_TIMES[n % len(VISIT_TIMES)]
        doc_label = d["doctor_name"]
        fields = {"with": f"{doc_label}, {d['specialty']} OPD", "specialty": d["specialty"], "provider_name": doc_label,
                  "date": visit_day.isoformat(), "time": hhmm, "demo": True, "demo_month": month_key}
        item_id = conn.execute(
            """insert into plan_items (doc_id, type, fields, source_quote, text_en, text_ta, text_hi, translated_at)
               values (%s, 'appointment', %s, %s, %s, %s, %s, now()) returning id""",
            (d["id"], Jsonb(fields), f"Demo follow-up with {doc_label} (added for the {month_key} demo)",
             TEXT["en"].format(doc=doc_label), TEXT["ta"].format(doc=doc_label), TEXT["hi"].format(doc=doc_label)),
        ).fetchone()["id"]
        conn.execute("insert into tasks (plan_item_id, scheduled_at) values (%s, %s) on conflict do nothing",
                     (item_id, datetime.combine(visit_day, time.fromisoformat(hhmm), TZ)))
        visits += 1
        print(f"  {d['patient_id']}: follow-up {visit_day} {hhmm} with {doc_label}")

    conn.commit()
print(f"cleared {cleared} old missed/pending doses · added {doses} doses to {last} · added {visits} follow-ups")
