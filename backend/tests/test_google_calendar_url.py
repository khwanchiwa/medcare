from urllib.parse import parse_qs, urlparse

from app.services.google_calendar_url import build_google_calendar_event_url


def calendar_params(appointment: dict) -> dict[str, list[str]]:
    url = build_google_calendar_event_url(appointment)
    parsed = urlparse(url)
    assert parsed.scheme == "https"
    assert parsed.netloc == "calendar.google.com"
    assert parsed.path == "/calendar/render"
    return parse_qs(parsed.query)


def test_google_calendar_url_contains_encoded_medical_appointment_data():
    params = calendar_params(
        {
            "title": "นัดตรวจหัวใจ & รับยา",
            "hospital": "โรงพยาบาลมหาวิทยาลัย",
            "appointment_date": "2026-07-20",
            "appointment_time": "09:30:00",
            "notes": "งดอาหารและน้ำ 8 ชั่วโมง",
        }
    )

    assert params["action"] == ["TEMPLATE"]
    assert params["text"] == ["นัดตรวจหัวใจ & รับยา"]
    assert params["dates"] == ["20260720T093000/20260720T103000"]
    assert params["ctz"] == ["Asia/Bangkok"]
    assert params["location"] == ["โรงพยาบาลมหาวิทยาลัย"]
    assert params["details"] == [
        "ข้อปฏิบัติก่อนพบแพทย์: งดอาหารและน้ำ 8 ชั่วโมง"
    ]


def test_google_calendar_url_handles_event_end_on_next_day():
    params = calendar_params(
        {
            "title": "ตรวจติดตาม",
            "hospital": None,
            "appointment_date": "2026-12-31",
            "appointment_time": "23:30",
            "notes": None,
        }
    )

    assert params["dates"] == ["20261231T233000/20270101T003000"]
    assert params["details"] == ["สร้างจาก MedCare"]
    assert "location" not in params
