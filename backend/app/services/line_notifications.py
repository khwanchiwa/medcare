import hashlib
from datetime import datetime, timedelta, timezone

from supabase import Client

from app.database.supabase import fetch_one_or_none
from app.services import line_messaging


def queue_message(
    admin: Client,
    user_id: str,
    message: str,
    deduplication_key: str,
    scheduled_for: datetime | None = None,
) -> None:
    admin.table("line_message_deliveries").upsert({
        "user_id": user_id,
        "message": message,
        "deduplication_key": deduplication_key,
        "scheduled_for": (scheduled_for or datetime.now(timezone.utc)).isoformat(),
    }, on_conflict="deduplication_key", ignore_duplicates=True).execute()


def queue_appointment_created(admin: Client, appointment: dict) -> None:
    queue_message(
        admin,
        str(appointment["patient_id"]),
        f"MedCare: เพิ่มนัดหมายใหม่\n{appointment['title']}\nวันที่ {appointment['appointment_date']} เวลา {str(appointment['appointment_time'])[:5]} น.\nสถานที่ {appointment.get('hospital') or 'ไม่ระบุ'}",
        f"appointment:{appointment['id']}:created",
    )


def queue_appointment_updated(admin: Client, appointment: dict) -> None:
    revision = hashlib.sha256(
        "|".join(
            str(appointment.get(key) or "")
            for key in ("title", "hospital", "appointment_date", "appointment_time", "notes")
        ).encode("utf-8")
    ).hexdigest()[:16]
    queue_message(
        admin,
        str(appointment["patient_id"]),
        f"MedCare: มีการแก้ไขนัดหมาย\n{appointment['title']}\nวันที่ {appointment['appointment_date']} เวลา {str(appointment['appointment_time'])[:5]} น.",
        f"appointment:{appointment['id']}:updated:{revision}",
    )


def deliver_due_messages(admin: Client, limit: int = 100) -> dict[str, int]:
    now = datetime.now(timezone.utc)
    rows = (
        admin.table("line_message_deliveries")
        .select("*")
        .in_("status", ["pending", "retrying"])
        .lte("scheduled_for", now.isoformat())
        .order("scheduled_for")
        .limit(limit)
        .execute().data or []
    )
    result = {"sent": 0, "failed": 0, "skipped": 0}
    for row in rows:
        connection = fetch_one_or_none(
            admin.table("line_connections")
            .select("line_user_id,status")
            .eq("user_id", row["user_id"])
        )
        if not connection or connection["status"] != "connected":
            admin.table("line_message_deliveries").update({"status": "skipped"}).eq("id", row["id"]).execute()
            result["skipped"] += 1
            continue
        attempt = int(row["attempt_count"]) + 1
        admin.table("line_message_deliveries").update({
            "status": "processing", "attempt_count": attempt
        }).eq("id", row["id"]).execute()
        try:
            line_messaging.push_text(connection["line_user_id"], row["message"])
            admin.table("line_message_deliveries").update({
                "status": "sent", "sent_at": now.isoformat(), "last_error": None
            }).eq("id", row["id"]).execute()
            result["sent"] += 1
        except Exception as exc:
            terminal = attempt >= 5
            admin.table("line_message_deliveries").update({
                "status": "failed" if terminal else "retrying",
                "scheduled_for": (now + timedelta(minutes=2 ** attempt)).isoformat(),
                "last_error": str(exc)[:500],
            }).eq("id", row["id"]).execute()
            result["failed"] += 1
    return result
