from __future__ import annotations

from types import SimpleNamespace

from services.huggingface_gemma_service import HuggingFaceGemmaService


class FakeClient:
    def __init__(self, content: str | None = None, error: Exception | None = None) -> None:
        self.content = content
        self.error = error
        self.request = None

    def chat_completion(self, **kwargs):
        self.request = kwargs
        if self.error:
            raise self.error
        message = SimpleNamespace(content=self.content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_uses_corrected_text_without_changing_numbers():
    client = FakeClient(
        "รับประทาน __MEDICAL_NUMBER_A__ เม็ด เวลา __MEDICAL_NUMBER_B__ เช้า"
    )
    service = HuggingFaceGemmaService(client=client)

    result = service.correct_ocr_text("รับประทาน 1 เม็ด เวลา 08:00 เข้า")

    assert result == "รับประทาน 1 เม็ด เวลา 08:00 เช้า"
    assert client.request["model"] == "google/gemma-3-4b-it"
    assert "__MEDICAL_NUMBER_A__" in client.request["messages"][1]["content"]


def test_falls_back_when_api_fails():
    original = "รับประทานวันละ 2 ครั้ง"
    service = HuggingFaceGemmaService(client=FakeClient(error=TimeoutError("timeout")))

    assert service.correct_ocr_text(original) == original


def test_falls_back_when_model_changes_a_number():
    original = "รับประทาน 1 เม็ด เวลา 08:00"
    service = HuggingFaceGemmaService(
        client=FakeClient("รับประทาน 2 เม็ด เวลา __MEDICAL_NUMBER_B__")
    )

    assert service.correct_ocr_text(original) == original


def test_without_token_keeps_existing_pipeline_behavior(monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    original = "ข้อความจาก PaddleOCR"

    assert HuggingFaceGemmaService().correct_ocr_text(original) == original


def test_corrects_multiple_lines_and_removes_empty_ocr_lines():
    client = FakeClient("รับประทานครั้งละ __MEDICAL_NUMBER_A__ เม็ด\n\nทานหลังอาหาร")
    service = HuggingFaceGemmaService(client=client)

    result = service.correct_ocr_text("รบประทานครงละ 1 เมด\n\nทานหลงอาหาร")

    assert result == "รับประทานครั้งละ 1 เม็ด\nทานหลังอาหาร"


def test_allows_deduplication_and_line_merge_without_changing_numbers():
    client = FakeClient("รับประทานครั้งละ __MEDICAL_NUMBER_A__ เม็ด")
    service = HuggingFaceGemmaService(client=client)

    result = service.correct_ocr_text(
        "รับประทาน ครั้งละ 1 เม็ด\nรับประทาน ครั้งละ\n1 เม็ด"
    )

    assert result == "รับประทานครั้งละ 1 เม็ด"


def test_prompt_allows_minimum_edit_thai_diacritic_corrections():
    expected_rules = (
        "เยน -> เย็น",
        "ปวดหว -> ปวดหัว",
        "เชา -> เช้า",
        "ครง -> ครั้ง",
        "เมด -> เม็ด",
        "หลงอาหาร -> หลังอาหาร",
        "ห้ามเพิ่ม ลบ หรือแทนที่คำทั้งคำ",
    )

    from services.huggingface_gemma_service import SYSTEM_PROMPT

    assert all(rule in SYSTEM_PROMPT for rule in expected_rules)


def test_deterministic_cleanup_handles_required_duplicate_and_spacing_examples():
    cleanup = HuggingFaceGemmaService._minimum_edit_cleanup

    assert cleanup("วันละ วันละ 2 ครั้ง") == "วันละ 2 ครั้ง"
    assert cleanup("หลังอาหาร หลังอาหาร เช้า เย็น") == "หลังอาหาร เช้า เย็น"
    assert cleanup("รับประทาน ครั้งละ\n1 เม็ด") == "รับประทานครั้งละ 1 เม็ด"
    assert cleanup("เช้า\nเย็น") == "เช้า เย็น"
    assert cleanup("OrD-.1.2\n20 . MG\n1  เม็ด") == "Ord-1.2\n20 MG\n1 เม็ด"
