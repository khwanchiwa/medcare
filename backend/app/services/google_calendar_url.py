from datetime import date, datetime, time, timedelta
from typing import Any, Mapping
from urllib.parse import urlencode

GOOGLE_CALENDAR_EVENT_URL = "https://calendar.google.com/calendar/render"
DEFAULT_EVENT_DURATION = timedelta(hours=1)
DEFAULT_TIMEZONE = "Asia/Bangkok"


def _as_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _as_time(value: Any) -> time:
    if isinstance(value, datetime):
        return value.time().replace(tzinfo=None)
    if isinstance(value, time):
        return value.replace(tzinfo=None)
    return time.fromisoformat(str(value))


def _compact(value: datetime) -> str:
    return value.strftime("%Y%m%dT%H%M%S")


def build_google_calendar_event_url(appointment: Mapping[str, Any]) -> str:
    """Build a pre-filled Google Calendar event URL without OAuth or API access."""
    event_date = _as_date(appointment["appointment_date"])
    event_time = _as_time(appointment["appointment_time"])
    starts_at = datetime.combine(event_date, event_time)
    ends_at = starts_at + DEFAULT_EVENT_DURATION
    notes = str(appointment.get("notes") or "").strip()

    params = {
        "action": "TEMPLATE",
        "text": str(appointment["title"]).strip(),
        "dates": f"{_compact(starts_at)}/{_compact(ends_at)}",
        "ctz": DEFAULT_TIMEZONE,
        "details": (
            f"ข้อปฏิบัติก่อนพบแพทย์: {notes}"
            if notes
            else "สร้างจาก MedCare"
        ),
        "location": str(appointment.get("hospital") or "").strip(),
    }
    return f"{GOOGLE_CALENDAR_EVENT_URL}?{urlencode(params)}"


def with_google_calendar_url(appointment: Mapping[str, Any]) -> dict[str, Any]:
    result = dict(appointment)
    result["google_calendar_url"] = build_google_calendar_event_url(result)
    return result
