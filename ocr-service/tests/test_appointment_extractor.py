from extractors.appointment_extractor import AppointmentExtractor


def test_preparation_instruction_skips_appointment_location():
    raw_text = "\n".join(
        [
            "วันนัด 20 กุมภาพันธ์ 2569",
            "เวลา 08:30-08:30",
            "กรุณาติดต่อ : นัดไปห้องตรวจ กายภาพบำบัด",
            "คำแนะนำ",
            "1. กรุณานำบัตรประชาชนและบัตรนัดมาด้วย",
            "2. สวมหน้ากากอนามัยก่อนเข้ารับบริการ",
        ]
    )

    result = AppointmentExtractor().extract(raw_text, [])

    assert result["preparation_instruction"] == (
        "1. กรุณานำบัตรประชาชนและบัตรนัดมาด้วย "
        "2. สวมหน้ากากอนามัยก่อนเข้ารับบริการ"
    )


def test_location_only_is_not_reported_as_preparation_instruction():
    raw_text = "\n".join(
        [
            "วันนัด 20 กุมภาพันธ์ 2569",
            "เวลา 08:30-08:30",
            "ข้อปฏิบัติก่อนพบแพทย์",
            "กรุณาติดต่อ : นัดไปห้องตรวจ กายภาพบำบัด",
        ]
    )

    result = AppointmentExtractor().extract(raw_text, [])

    assert result["preparation_instruction"] == "ไม่พบ"


def test_ocr_typo_in_advice_header_still_collects_numbered_instructions():
    raw_text = "\n".join(
        [
            "กรุณาติดส่อ :",
            "นัด่ไปห้องทรวจะ กายมภาพนำบัด",
            "คำแนหำ",
            "2 ทาท่านมีอารคิดปกสีก่อนันนัด กรุณามาพบนหน้งน",
            "3 ารณีศีไมสามารกมาศามน้ดทรือศั้งารปลี่ยน้องนมายติดท่อ",
        ]
    )

    result = AppointmentExtractor().extract(raw_text, [])

    assert result["preparation_instruction"] == (
        "2 ทาท่านมีอารคิดปกสีก่อนันนัด กรุณามาพบนหน้งน "
        "3 ารณีศีไมสามารกมาศามน้ดทรือศั้งารปลี่ยน้องนมายติดท่อ"
    )


def test_ocr_typo_in_preparation_header_is_not_returned_as_content():
    raw_text = "\n".join(
        [
            "ข้อปฏิบัติก่อนพบแพท์",
            "กรุณาติดต่อ : นัดไปห้องตรวจ กายภาพบำบัด",
        ]
    )

    result = AppointmentExtractor().extract(raw_text, [])

    assert result["preparation_instruction"] == "ไม่พบ"
