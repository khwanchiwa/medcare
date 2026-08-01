from core.validator import DataValidator


def test_corrects_khao_only_as_medicine_schedule_morning():
    result = DataValidator().validate(
        "MedicineLabel",
        {
            "medicine_name": "Aspirin EC TAB 81 MG",
            "usage_instruction": "รับประทาน ครั้งละ 1 เม็ด วันละ 1 ครั้ง หลังอาหาร เข้า",
        },
    )

    assert result["usage_instruction"] == (
        "รับประทาน ครั้งละ 1 เม็ด วันละ 1 ครั้ง หลังอาหาร เช้า"
    )


def test_does_not_replace_khao_outside_schedule_context():
    result = DataValidator().validate(
        "MedicineLabel",
        {
            "medicine_name": "ตัวอย่างยา",
            "usage_instruction": "ห้ามนำยาเข้าใกล้ความร้อน",
        },
    )

    assert result["usage_instruction"] == "ห้ามนำยาเข้าใกล้ความร้อน"


def test_corrects_appointment_water_typo_without_removing_food_instruction():
    result = DataValidator().validate(
        "Appointment",
        {
            "appointment_date": "3 พฤศจิกายน 2568",
            "appointment_time": "08:30",
            "preparation_instruction": "งดนำงดอาหาร",
        },
    )

    assert result["preparation_instruction"] == "งดน้ำงดอาหาร"
