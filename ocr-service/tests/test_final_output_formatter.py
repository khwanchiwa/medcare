from core.final_output_formatter import FinalOutputFormatter


def test_success_output_preserves_the_complete_top_level_contract():
    result = FinalOutputFormatter().format(
        "success",
        "MedicineLabel",
        {
            "medicine_name": "Paracetamol 500 mg",
            "usage_instruction": "Take one tablet",
        },
        None,
    )

    assert set(result) == {"status", "document_type", "data", "error"}
    assert result["error"] is None
