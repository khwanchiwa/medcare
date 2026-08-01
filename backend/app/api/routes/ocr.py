from pathlib import Path
from datetime import datetime, timezone
import json
import logging
import re
from uuid import uuid4

import httpx
from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.api.deps import CurrentUser
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_SIZE = 10 * 1024 * 1024
BACKEND_ROOT = Path(__file__).resolve().parents[3]
WORKSPACE_OCR_TRACE_DIR = (
    BACKEND_ROOT.parent / "ocr-service" / "runtime" / "debug" / "pipeline_trace"
)
BACKEND_PIPELINE_TRACE_DIR = (
    WORKSPACE_OCR_TRACE_DIR
    if WORKSPACE_OCR_TRACE_DIR.parent.parent.parent.exists()
    else BACKEND_ROOT / "runtime" / "debug" / "pipeline_trace"
)


def _write_backend_mapping_trace(document_type: str, mapping_input: dict, final_json: dict) -> None:
    """Write diagnostic data without affecting the API response path."""
    try:
        BACKEND_PIPELINE_TRACE_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        trace_path = BACKEND_PIPELINE_TRACE_DIR / (
            f"{timestamp}_{document_type.lower()}_{uuid4().hex}_backend_trace.json"
        )
        trace_path.write_text(
            json.dumps(
                {
                    "artifact_type": "backend_mapping_trace",
                    "backend_mapping_input": mapping_input,
                    "final_json": final_json,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    except OSError as exc:
        logger.warning("Unable to write backend OCR diagnostic trace: %s", exc)


def _clean_ocr_value(value: object) -> str:
    text = str(value or "").strip()
    return "" if text in {"ไม่พบ", "ไม่ระบุ", "None", "null"} else text


def _map_appointment_result(result: dict) -> dict:
    data = result.get("data") or {}
    return {
        "document_type": "Appointment",
        "appointment_date": _clean_ocr_value(data.get("appointment_date")),
        "appointment_time": _clean_ocr_value(data.get("appointment_time")),
        "preparation_instruction": _clean_ocr_value(data.get("preparation_instruction")),
    }


def _thai_digits_to_arabic(value: str) -> str:
    return value.translate(str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789"))


def _medicine_form_fields(medicine_name: str, instruction: str) -> dict:
    normalized_name = _thai_digits_to_arabic(medicine_name)
    normalized_instruction = _thai_digits_to_arabic(instruction)
    dosage_match = re.search(
        r"(?i)(\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|มก\.?|ไมโครกรัม|กรัม|มล\.?)"
        r"(?:\s*/\s*\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|มก\.?|ไมโครกรัม|กรัม|มล\.?))?)",
        normalized_name,
    )
    quantity_match = re.search(
        r"(?i)ครั้งละ\s*([^,.\n]+?(?:เม็ด|แคปซูล|ช้อนชา|ช้อนโต๊ะ|mL|ml|มล\.?))",
        normalized_instruction,
    )
    quantity = quantity_match.group(1).strip() if quantity_match else ""
    if quantity and not re.search(
        r"\d|ครึ่ง|หนึ่ง|สอง|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า",
        quantity,
    ):
        quantity = ""
    frequency_match = re.search(r"((?:วันละ\s*[^,.]+?ครั้ง)|(?:ทุก\s*\d+(?:\s*[-–]\s*\d+)?\s*ชั่วโมง)|(?:เมื่อมีอาการ))", normalized_instruction)
    meal_timing_match = re.search(
        r"((?:ก่อน|หลัง)\s*อาหาร(?:\s*\d+(?:\.\d+)?\s*(?:นาที|ชั่วโมง))?)",
        normalized_instruction,
    )
    frequency_parts = [
        match.group(1).strip()
        for match in (frequency_match, meal_timing_match)
        if match
    ]
    return {
        "dosage": dosage_match.group(1).strip() if dosage_match else "",
        "quantity": quantity,
        "frequency": " ".join(dict.fromkeys(frequency_parts)),
        "reminder_times": [],
        "start_date": "",
        "end_date": "",
    }


async def _process_document(
    file: UploadFile,
    expected_type: str,
    invalid_document_message: str,
) -> dict:
    filename = Path(file.filename or "document.jpg").name
    extension = Path(filename).suffix.lower()
    if file.content_type not in ALLOWED_IMAGE_TYPES or extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="รองรับเฉพาะไฟล์ JPG, PNG และ WebP",
        )

    contents = await file.read(MAX_IMAGE_SIZE + 1)
    if not contents:
        raise HTTPException(status_code=400, detail="ไฟล์ภาพว่างเปล่า")
    if len(contents) > MAX_IMAGE_SIZE:
        raise HTTPException(status_code=413, detail="ไฟล์ภาพต้องมีขนาดไม่เกิน 10 MB")

    try:
        async with httpx.AsyncClient(timeout=settings.ocr_timeout_seconds) as client:
            response = await client.post(
                f"{settings.ocr_api_url.rstrip('/')}/ocr/process",
                files={"file": (filename, contents, file.content_type)},
                headers=(
                    {"X-OCR-API-Key": settings.ocr_api_key}
                    if settings.ocr_api_key
                    else None
                ),
            )
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=504,
            detail="โมเดล OCR ใช้เวลาประมวลผลนานเกินไป กรุณาลองใหม่",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail="ไม่สามารถเชื่อมต่อโมเดล OCR ได้ กรุณาเปิดบริการ PJ_OCR69 ที่พอร์ต 8001",
        ) from exc

    if response.status_code >= 400:
        try:
            upstream_payload = response.json()
            upstream_detail = (
                upstream_payload.get("detail")
                if isinstance(upstream_payload, dict)
                else None
            )
        except ValueError:
            upstream_detail = None
        raise HTTPException(
            status_code=502,
            detail=upstream_detail or "โมเดล OCR ไม่สามารถประมวลผลภาพนี้ได้",
        )

    try:
        result = response.json()
    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail="บริการ OCR ส่งข้อมูลตอบกลับในรูปแบบที่ไม่ถูกต้อง",
        ) from exc
    if not isinstance(result, dict):
        raise HTTPException(
            status_code=502,
            detail="บริการ OCR ส่งข้อมูลตอบกลับในรูปแบบที่ไม่ถูกต้อง",
        )
    if result.get("status") != "success":
        raise HTTPException(
            status_code=422,
            detail=result.get("error") or "ไม่สามารถอ่านข้อความจากภาพได้",
        )
    if result.get("document_type") != expected_type:
        raise HTTPException(
            status_code=422,
            detail=invalid_document_message,
        )
    logger.debug("OCR upstream response: %s", result)
    return result


@router.post("/medicine")
async def scan_medicine_label(
    current_user: CurrentUser,
    file: UploadFile = File(...),
) -> dict:
    """Proxy a medicine-label image to the local PJ_OCR69 service."""
    result = await _process_document(
        file,
        expected_type="MedicineLabel",
        invalid_document_message="ภาพนี้ไม่ใช่ฉลากยา กรุณาถ่ายภาพฉลากยาให้ชัดเจน",
    )

    data = result.get("data") or {}
    medicine_name = _clean_ocr_value(data.get("medicine_name"))
    instruction = _clean_ocr_value(data.get("usage_instruction"))
    # _clean_ocr_value maps "ไม่พบ" (and blanks) to "", so review when nothing usable remains.
    needs_review = not instruction or "low_usage_ocr_confidence" in str(result.get("error") or "")
    form_fields = _medicine_form_fields(medicine_name, instruction)
    clean_medicine_name = medicine_name
    if form_fields["dosage"]:
        clean_medicine_name = re.sub(
            re.escape(form_fields["dosage"]),
            "",
            medicine_name,
            count=1,
            flags=re.IGNORECASE,
        ).strip(" -,:/")
    final_json = {
        "document_type": "MedicineLabel",
        "medicine_name": clean_medicine_name or medicine_name,
        **form_fields,
        "usage_instruction": instruction,
        "needs_review": needs_review,
        "warning": (
            "อ่านข้อความคำแนะนำการใช้ยาได้ไม่ชัด กรุณาตรวจจากฉลากและกรอกเอง"
            if needs_review
            else None
        ),
    }
    _write_backend_mapping_trace("MedicineLabel", data, final_json)
    return final_json


@router.post("/appointment")
async def scan_appointment(
    current_user: CurrentUser,
    file: UploadFile = File(...),
) -> dict:
    """Proxy an appointment image to the local PJ_OCR69 service."""
    result = await _process_document(
        file,
        expected_type="Appointment",
        invalid_document_message="ภาพนี้ไม่ใช่ใบนัด กรุณาถ่ายภาพใบนัดให้ชัดเจน",
    )
    mapped_result = _map_appointment_result(result)
    _write_backend_mapping_trace("Appointment", result.get("data") or {}, mapped_result)
    logger.debug("OCR appointment API response: %s", mapped_result)
    return mapped_result
