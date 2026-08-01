from datetime import datetime, timedelta, timezone

from supabase import Client

from app.services.line_notifications import deliver_due_messages, queue_message
from app.services.legacy_health import MEDICATION_SEPARATOR, parse_legacy_appointment_instruction

BANGKOK = timezone(timedelta(hours=7), "Asia/Bangkok")


def enqueue_scheduled_reminders(admin: Client, now: datetime | None = None) -> dict[str, int]:
    local_now = (now or datetime.now(BANGKOK)).astimezone(BANGKOK)
    minute = local_now.strftime("%H:%M")
    today = local_now.date().isoformat()
    queued = {"medications": 0, "appointments": 0}

    try:
        medications = (
            admin.table("medications").select("id,patient_id,name,dosage,reminder_times,start_date,end_date")
            .eq("is_active", True).contains("reminder_times", [minute]).execute().data or []
        )
    except Exception:
        medications = []
    for medication in medications:
        if medication.get("start_date") and medication["start_date"] > today:
            continue
        if medication.get("end_date") and medication["end_date"] < today:
            continue
        queue_message(
            admin, medication["patient_id"],
            f"MedCare: ถึงเวลารับประทานยา\n{medication['name']} {medication['dosage']}",
            f"medication:{medication['id']}:{today}:{minute}",
        )
        queued["medications"] += 1

    try:
        appointments = (
            admin.table("appointments").select("id,patient_id,title,hospital,appointment_date,appointment_time")
            .eq("status", "upcoming").gte("appointment_date", today).execute().data or []
        )
    except Exception:
        appointments = []
    for appointment in appointments:
        appointment_at = datetime.fromisoformat(
            f"{appointment['appointment_date']}T{str(appointment['appointment_time'])[:8]}"
        ).replace(tzinfo=BANGKOK)
        minutes_until = int((appointment_at - local_now).total_seconds() // 60)
        if minutes_until not in {1440, 60}:
            continue
        label = "อีก 1 วัน" if minutes_until == 1440 else "อีก 1 ชั่วโมง"
        queue_message(
            admin, appointment["patient_id"],
            f"MedCare: แจ้งเตือนนัดหมาย{label}\n{appointment['title']}\nเวลา {str(appointment['appointment_time'])[:5]} น.\n{appointment.get('hospital') or ''}",
            f"appointment:{appointment['id']}:reminder:{minutes_until}",
        )
        queued["appointments"] += 1
    _enqueue_legacy_reminders(admin, local_now, minute, today, queued)
    return queued | deliver_due_messages(admin)


def _enqueue_legacy_reminders(
    admin: Client,
    local_now: datetime,
    minute: str,
    today: str,
    queued: dict[str, int],
) -> None:
    """Support installations still using Users/Medicine/Appointment tables."""
    try:
        connections = (
            admin.table("line_connections")
            .select("user_id")
            .eq("status", "connected")
            .execute().data or []
        )
        for connection in connections:
            legacy_user = (
                admin.table("Users")
                .select("id")
                .eq("auth_user_id", connection["user_id"])
                .maybe_single()
                .execute()
            )
            if not legacy_user or not legacy_user.data:
                continue
            legacy_id = legacy_user.data["id"]
            medicines = (
                admin.table("Medicine")
                .select("id,med_name,dosage_instr,med_time")
                .eq("user_id", legacy_id)
                .execute().data or []
            )
            for medicine in medicines:
                times = {item.strip()[:5] for item in str(medicine.get("med_time") or "").split(",")}
                if minute not in times:
                    continue
                dosage = str(medicine.get("dosage_instr") or "").split(MEDICATION_SEPARATOR, 1)[0]
                queue_message(
                    admin,
                    connection["user_id"],
                    f"MedCare: ถึงเวลารับประทานยา\n{medicine.get('med_name') or 'ยา'} {dosage}",
                    f"legacy-medication:{medicine['id']}:{today}:{minute}",
                )
                queued["medications"] += 1

            appointments = (
                admin.table("Appointment")
                .select("id,app_date,app_time,app_instr")
                .eq("user_id", legacy_id)
                .gte("app_date", today)
                .execute().data or []
            )
            for appointment in appointments:
                appointment_at = datetime.fromisoformat(
                    f"{appointment['app_date']}T{str(appointment['app_time'])[:8]}"
                ).replace(tzinfo=BANGKOK)
                minutes_until = int((appointment_at - local_now).total_seconds() // 60)
                if minutes_until not in {1440, 60}:
                    continue
                title, hospital, _ = parse_legacy_appointment_instruction(
                    appointment.get("app_instr")
                )
                label = "อีก 1 วัน" if minutes_until == 1440 else "อีก 1 ชั่วโมง"
                queue_message(
                    admin,
                    connection["user_id"],
                    f"MedCare: แจ้งเตือนนัดหมาย{label}\n{title}\nเวลา {str(appointment['app_time'])[:5]} น.\n{hospital or ''}",
                    f"legacy-appointment:{appointment['id']}:reminder:{minutes_until}",
                )
                queued["appointments"] += 1
    except Exception:
        # Legacy tables are optional in normalized installations.
        return
