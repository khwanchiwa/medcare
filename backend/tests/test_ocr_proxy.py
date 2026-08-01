import asyncio
from io import BytesIO

from starlette.datastructures import Headers, UploadFile

from app.api.routes import ocr


class _FakeResponse:
    status_code = 200

    @staticmethod
    def json():
        return {
            "status": "success",
            "document_type": "MedicineLabel",
            "data": {},
        }


class _FakeAsyncClient:
    last_request: dict | None = None

    def __init__(self, **kwargs):
        self.kwargs = kwargs

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return None

    async def post(self, url, **kwargs):
        type(self).last_request = {"url": url, **kwargs}
        return _FakeResponse()


def _image_upload() -> UploadFile:
    return UploadFile(
        file=BytesIO(b"valid-image-placeholder"),
        filename="label.jpg",
        headers=Headers({"content-type": "image/jpeg"}),
    )


def test_ocr_proxy_sends_configured_api_key(monkeypatch):
    monkeypatch.setattr(ocr.httpx, "AsyncClient", _FakeAsyncClient)
    monkeypatch.setattr(ocr.settings, "ocr_api_url", "http://ocr:8001")
    monkeypatch.setattr(ocr.settings, "ocr_api_key", "shared-secret")

    asyncio.run(ocr._process_document(_image_upload(), "MedicineLabel", "invalid"))

    assert _FakeAsyncClient.last_request["url"] == "http://ocr:8001/ocr/process"
    assert _FakeAsyncClient.last_request["headers"] == {
        "X-OCR-API-Key": "shared-secret"
    }


def test_ocr_proxy_omits_api_key_header_when_disabled(monkeypatch):
    monkeypatch.setattr(ocr.httpx, "AsyncClient", _FakeAsyncClient)
    monkeypatch.setattr(ocr.settings, "ocr_api_key", "")

    asyncio.run(ocr._process_document(_image_upload(), "MedicineLabel", "invalid"))

    assert _FakeAsyncClient.last_request["headers"] is None


def test_medicine_form_fields_keep_frequency_and_meal_timing_together():
    fields = ocr._medicine_form_fields(
        "Dicloxaman 250mg",
        "รับประทานครั้งละ 1 เม็ด ก่อนอาหาร 1 ชั่วโมง วันละ 4 ครั้ง",
    )

    assert fields["dosage"] == "250mg"
    assert fields["quantity"] == "1 เม็ด"
    assert fields["frequency"] == "วันละ 4 ครั้ง ก่อนอาหาร 1 ชั่วโมง"


def test_low_confidence_medicine_keeps_instruction_for_preview(monkeypatch):
    async def fake_process_document(*args, **kwargs):
        return {
            "status": "success",
            "document_type": "MedicineLabel",
            "data": {
                "medicine_name": "Dicloxaman 250mg",
                "usage_instruction": (
                    "รับประทานครั้งละ 1 เม็ด ก่อนอาหาร 1 ชั่วโมง "
                    "วันละ 4 ครั้ง"
                ),
            },
            "error": "low_usage_ocr_confidence:0.5352",
        }

    monkeypatch.setattr(ocr, "_process_document", fake_process_document)
    result = asyncio.run(
        ocr.scan_medicine_label(current_user={}, file=_image_upload())
    )

    assert result["medicine_name"] == "Dicloxaman"
    assert result["dosage"] == "250mg"
    assert result["quantity"] == "1 เม็ด"
    assert result["frequency"] == "วันละ 4 ครั้ง ก่อนอาหาร 1 ชั่วโมง"
    assert result["usage_instruction"].startswith("รับประทานครั้งละ 1 เม็ด")
    assert result["needs_review"] is True


def test_medicine_form_fields_support_compound_strength_without_inference():
    fields = ocr._medicine_form_fields(
        "Amoxicillin 250 mg/5 mL",
        "รับประทานครั้งละ 5 mL ทุก 8 ชั่วโมง",
    )

    assert fields["dosage"] == "250 mg/5 mL"
    assert fields["quantity"] == "5 mL"
    assert fields["frequency"] == "ทุก 8 ชั่วโมง"

    missing = ocr._medicine_form_fields("Amoxicillin", "รับประทานครั้งละ เม็ด")
    assert missing["dosage"] == ""
    assert missing["quantity"] == ""
    assert missing["frequency"] == ""


def test_medicine_form_fields_leaves_reminder_times_for_user_input():
    fields = ocr._medicine_form_fields(
        "Dicloxaman 250mg",
        "รับประทานครั้งละ 1 เม็ด ก่อนอาหาร 1 ชั่วโมง วันละ 4 ครั้ง "
        "เช้า-กลางวัน-เย็น-ก่อนนอน",
    )

    assert fields["reminder_times"] == []
