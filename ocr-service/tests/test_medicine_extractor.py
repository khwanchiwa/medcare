from extractors.medicine_extractor import MedicineExtractor
import pytest


def test_medicine_name_preserves_strength_and_removes_pack_size():
    result = MedicineExtractor().extract(
        "Dicloxaman 250mg 10's\nรับประทานครั้งละ 1 เม็ด วันละ 4 ครั้ง",
        [],
    )

    assert result["medicine_name"] == "Dicloxaman 250mg"
    assert "ครั้งละ 1 เม็ด" in result["usage_instruction"]


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("Metformin 500 mg", "Metformin 500 MG"),
        ("Cetirizine 10 MG 20 TAB", "Cetirizine 10 MG"),
        ("Amoxicillin 250 mg/5 mL 1 bottle", "Amoxicillin 250 MG / 5 ML 1 bottle"),
    ],
)
def test_medicine_name_rules_work_for_different_labels(label, expected):
    result = MedicineExtractor().extract(
        f"{label}\nรับประทานครั้งละ 1 เม็ด วันละ 2 ครั้ง",
        [],
    )

    assert result["medicine_name"] == expected


def test_extractor_does_not_invent_missing_dose_or_frequency():
    result = MedicineExtractor().extract(
        "ชื่อยา: Amoxicillin\nรับประทานครั้งละ เม็ด",
        [],
    )

    assert result["medicine_name"] == "Amoxicillin"
    assert "ครั้งละ เม็ด" in result["usage_instruction"]
