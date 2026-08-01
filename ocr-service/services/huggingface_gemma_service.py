from __future__ import annotations

import logging
import os
import re
from collections import Counter
from typing import Any

from huggingface_hub import InferenceClient

logger = logging.getLogger("pj_ocr69.huggingface_gemma")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(handler)
logger.propagate = False

SYSTEM_PROMPT = """คุณเป็นระบบแก้ไขข้อความ OCR สำหรับเอกสารทางการแพทย์

หน้าที่ของคุณคือแก้ไขเฉพาะข้อผิดพลาดที่เกิดจาก OCR โดยยึดข้อความต้นฉบับเป็นหลัก

กฎที่ต้องปฏิบัติอย่างเคร่งครัด

1. ห้ามเพิ่มข้อมูลใหม่ที่ไม่มีอยู่ในข้อความต้นฉบับ
2. ห้ามเดาหรือแต่งข้อความเอง
3. ห้ามเปลี่ยนความหมายของข้อความ
4. ห้ามสรุป ห้ามอธิบาย และห้ามตอบเป็นประโยคอื่น
5. แก้ไขเฉพาะข้อผิดพลาดของ OCR เช่น
   - ตัวอักษรตกหล่น
   - สระหรือวรรณยุกต์หาย
   - ตัวอักษรไทยที่ OCR อ่านผิด
   - เว้นวรรคผิด
6. หากไม่มั่นใจว่าควรแก้อย่างไร ให้คงข้อความเดิมไว้
7. หากมีหลายความเป็นไปได้ ให้เลือกแบบที่ใช้การแก้ไขน้อยที่สุด (Minimum Edit)
8. ผลลัพธ์ต้องเป็นข้อความที่แก้ไขแล้วเท่านั้น ห้ามมีคำอธิบายเพิ่มเติม
9. อนุญาตให้แก้ไขสระ วรรณยุกต์ และเครื่องหมายภาษาไทยที่ OCR อ่านผิดหรือขาดหาย หากการแก้ไขทำให้เกิดคำภาษาไทยที่ถูกต้องและยังคงความหมายเดิม
   ตัวอย่าง:
   เยน -> เย็น
   ปวดหว -> ปวดหัว
   เชา -> เช้า
   ครง -> ครั้ง
   เมด -> เม็ด
   หลงอาหาร -> หลังอาหาร
   ห้ามเปลี่ยนเป็นคำอื่นที่มีความหมายต่างออกไป
   หากมีความเป็นไปได้หลายแบบและไม่สามารถระบุได้จากข้อความเดิม ให้คงข้อความเดิมไว้
10. หากคำที่ OCR อ่านได้แตกต่างจากคำภาษาไทยเพียงสระ วรรณยุกต์ หรือเครื่องหมายกำกับเสียง และสามารถแก้ไขให้เป็นคำที่ถูกต้องได้โดยใช้การแก้ไขน้อยที่สุด (Minimum Edit) ให้แก้ไขได้ แต่ห้ามเพิ่ม ลบ หรือแทนที่คำทั้งคำ
11. หากพบข้อความหรือวลีที่ซ้ำกันจากความผิดพลาดของ OCR ให้ลบเฉพาะส่วนที่ซ้ำ โดยต้องไม่ลบข้อมูลที่มีความหมายต่างกัน
   ตัวอย่าง:
   รับประทาน ครั้งละ __MEDICAL_NUMBER_A__ เม็ด / รับประทาน ครั้งละ / __MEDICAL_NUMBER_A__ เม็ด -> รับประทานครั้งละ __MEDICAL_NUMBER_A__ เม็ด
   วันละ วันละ __MEDICAL_NUMBER_A__ ครั้ง -> วันละ __MEDICAL_NUMBER_A__ ครั้ง
   หลังอาหาร หลังอาหาร เช้า เย็น -> หลังอาหาร เช้า เย็น
12. หากข้อความถูกแบ่งหลายบรรทัดจาก OCR แต่เป็นข้อความเดียวกัน ให้รวมเป็นข้อความเดียวโดยคงลำดับเดิม และห้ามเพิ่มคำใหม่
   ตัวอย่าง:
   รับประทาน ครั้งละ / __MEDICAL_NUMBER_A__ เม็ด -> รับประทานครั้งละ __MEDICAL_NUMBER_A__ เม็ด
   เช้า / เย็น -> เช้า เย็น
13. อนุญาตให้แก้ไขตัวอักษร สระ วรรณยุกต์ เครื่องหมาย และช่องว่างที่ OCR อ่านผิดหรือขาดหาย หากสามารถแก้ไขให้เป็นคำที่ถูกต้องได้โดยใช้การแก้ไขน้อยที่สุด (Minimum Edit) และไม่เปลี่ยนความหมายเดิม หากมีหลายความเป็นไปได้หรือไม่มีหลักฐานเพียงพอ ให้คงข้อความเดิม
14. หากข้อความ OCR มีสัญลักษณ์ อักขระ หรือช่องว่างที่เกิดจากความผิดพลาดและไม่มีผลต่อความหมาย ให้แก้ไขหรือลบออก เช่น OrD-.1.2 -> Ord-1.2, 20 . MG -> 20 MG และ 1  เม็ด -> 1 เม็ด
15. ห้ามสร้างข้อความใหม่จากการตีความ ห้ามเติมคำ ประโยค หรือข้อมูลที่ไม่มีอยู่ในข้อความ OCR เช่น รับเข้า ต้องคงเป็น รับเข้า และห้ามแก้เป็น ครั้ง เช้า
16. หากข้อความมีหลายความเป็นไปได้ ให้เลือกการแก้ไขที่ใช้การเปลี่ยนแปลงน้อยที่สุด (Minimum Edit) หากไม่สามารถตัดสินได้ ให้คงข้อความเดิม
17. ห้ามเปลี่ยนลำดับของข้อความ ให้คงลำดับคำและลำดับบรรทัดตาม OCR เดิม ห้ามเรียบเรียงใหม่ ห้ามสรุป และห้ามจัดรูปประโยคใหม่ ยกเว้นการรวมบรรทัดตามข้อ 12 โดยต้องคงลำดับเดิม
18. ผลลัพธ์ต้องเป็นข้อความที่แก้ไขแล้วเท่านั้น ห้ามอธิบาย ห้ามใส่หมายเหตุ ห้ามใส่ Markdown ห้ามใส่เครื่องหมายคำพูด และห้ามตอบอย่างอื่นนอกจากข้อความที่แก้ไขแล้ว
19. ให้ความสำคัญกับคำที่ใช้บ่อยในเอกสารทางการแพทย์และฉลากยา เช่น รับประทาน ครั้ง เม็ด วันละ หลังอาหาร ก่อนอาหาร เช้า กลางวัน เย็น ก่อนนอน โดยแก้เฉพาะเมื่อแตกต่างเพียงตัวอักษร สระ วรรณยุกต์ เครื่องหมาย หรือช่องว่างและยังคงความหมายเดิม หากต้องคาดเดาหรือเพิ่มข้อมูลใหม่ ให้คงข้อความเดิมไว้
20. ข้อความรูปแบบ __MEDICAL_NUMBER_*__ เป็นตัวแทนของตัวเลข ห้ามแก้ ลบ เพิ่ม ย้าย หรือทำซ้ำ

ตัวอย่าง

Input:
ปวดหว

Output:
ปวดหัว

Input:
รบประทานครงละ __MEDICAL_NUMBER_A__ เมด

Output:
รับประทานครั้งละ __MEDICAL_NUMBER_A__ เม็ด

Input:
ทานหลงอาหาร

Output:
ทานหลังอาหาร

Input:
ยา Paracetamo

Output:
ยา Paracetamol

Input:
Amoxicilin __MEDICAL_NUMBER_A__ mg

Output:
Amoxicillin __MEDICAL_NUMBER_A__ mg

Input:
__MEDICAL_NUMBER_A__ เม็ด วันละ __MEDICAL_NUMBER_B__ ครง

Output:
__MEDICAL_NUMBER_A__ เม็ด วันละ __MEDICAL_NUMBER_B__ ครั้ง

Input:
รับประทานวันละ __MEDICAL_NUMBER_A__ เม็ด หลังอาหารเชา

Output:
รับประทานวันละ __MEDICAL_NUMBER_A__ เม็ด หลังอาหารเช้า

หากข้อความไม่มีข้อผิดพลาด ให้ส่งข้อความเดิมกลับมาโดยไม่เปลี่ยนแปลง

หากการแก้ไขจำเป็นต้องอาศัยการคาดเดาหรือไม่มีหลักฐานจากข้อความเดิม ให้คงข้อความเดิมไว้ ห้ามเดาหรือสร้างคำใหม่โดยเด็ดขาด"""


class HuggingFaceGemmaError(RuntimeError):
    """Raised when the hosted Gemma response cannot be trusted."""


class HuggingFaceGemmaService:
    """Correct OCR text with hosted Gemma while preserving a safe raw-text fallback."""

    def __init__(self, client: Any | None = None) -> None:
        token = os.getenv("HF_TOKEN", "").strip()
        self.enabled = client is not None or bool(token)
        self.model = os.getenv("HF_GEMMA_MODEL", "google/gemma-3-4b-it").strip()
        self._client = client or (
            InferenceClient(
                provider=os.getenv("HF_GEMMA_PROVIDER", "auto").strip() or "auto",
                api_key=token,
                timeout=60,
            )
            if token
            else None
        )

    def correct_ocr_text(self, ocr_text: str) -> str:
        """Return corrected text, falling back to PaddleOCR text on any API failure."""
        if not isinstance(ocr_text, str) or not ocr_text.strip() or not self.enabled:
            return ocr_text

        try:
            protected_text, protected_values = self._protect_numbers(ocr_text)
            response = self._client.chat_completion(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": protected_text},
                ],
                max_tokens=2048,
                temperature=0.0,
            )
            response_text = response.choices[0].message.content
            corrected_text = self._restore_numbers(response_text, protected_values)
            self._validate_correction(ocr_text, corrected_text)
            logger.info("Hugging Face Gemma correction accepted for model %s", self.model)
            return self._minimum_edit_cleanup(corrected_text)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Hugging Face Gemma correction failed; using raw PaddleOCR text")
            return self._minimum_edit_cleanup(ocr_text)

    @staticmethod
    def _minimum_edit_cleanup(text: str) -> str:
        """Apply only deterministic spacing, adjacent-duplicate, and line-overlap fixes."""
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
        lines = [line for line in lines if line]

        deduplicated: list[str] = []
        index = 0
        while index < len(lines):
            current = lines[index]
            normalized_current = re.sub(r"\s+", "", current)
            if index + 2 < len(lines):
                following = re.sub(r"\s+", "", lines[index + 1] + lines[index + 2])
                if following == normalized_current:
                    deduplicated.append(current)
                    index += 3
                    continue
            if not deduplicated or current != deduplicated[-1]:
                deduplicated.append(current)
            index += 1

        cleaned_lines: list[str] = []
        for line in deduplicated:
            words = line.split()
            compact_words = [word for pos, word in enumerate(words) if pos == 0 or word != words[pos - 1]]
            line = " ".join(compact_words)
            line = re.sub(r"รับประทาน\s+ครั้งละ", "รับประทานครั้งละ", line)
            line = re.sub(r"(?i)\bOrD-\.(?=\d)", "Ord-", line)
            line = re.sub(r"(\d)\s+\.\s+(?=[A-Za-z])", r"\1 ", line)
            cleaned_lines.append(line)

        merged_lines: list[str] = []
        schedule_words = {"เช้า", "กลางวัน", "เย็น", "ก่อนนอน"}
        index = 0
        while index < len(cleaned_lines):
            line = cleaned_lines[index]
            if index + 1 < len(cleaned_lines):
                next_line = cleaned_lines[index + 1]
                if ("รับประทานครั้งละ" in line or "รับประทาน ครั้งละ" in line) and re.match(
                    r"^\d", next_line
                ):
                    merged_lines.append(f"{line} {next_line}")
                    index += 2
                    continue
                if line in schedule_words and next_line in schedule_words:
                    schedule_group = [line]
                    index += 1
                    while index < len(cleaned_lines) and cleaned_lines[index] in schedule_words:
                        schedule_group.append(cleaned_lines[index])
                        index += 1
                    merged_lines.append(" ".join(schedule_group))
                    continue
            merged_lines.append(line)
            index += 1
        return "\n".join(merged_lines).strip()

    @staticmethod
    def _protect_numbers(text: str) -> tuple[str, dict[str, str]]:
        """Replace medical numbers with non-numeric tokens before inference."""
        protected_values: dict[str, str] = {}

        def replace(match: re.Match[str]) -> str:
            index = len(protected_values)
            letters = ""
            while True:
                letters = chr(ord("A") + index % 26) + letters
                index = index // 26 - 1
                if index < 0:
                    break
            token = f"__MEDICAL_NUMBER_{letters}__"
            protected_values[token] = match.group(0)
            return token

        pattern = r"\d+(?:[.:/-]\d+)*"
        return re.sub(pattern, replace, text), protected_values

    @staticmethod
    def _restore_numbers(text: Any, protected_values: dict[str, str]) -> str:
        """Restore protected numbers and reject altered or missing placeholders."""
        if not isinstance(text, str):
            raise HuggingFaceGemmaError("Gemma returned non-text content")
        restored = text
        present_values = {
            value for token, value in protected_values.items() if restored.count(token) == 1
        }
        for token, value in protected_values.items():
            token_count = restored.count(token)
            if token_count > 1:
                raise HuggingFaceGemmaError("Gemma changed a protected numeric placeholder")
            if token_count == 0 and value not in present_values:
                raise HuggingFaceGemmaError("Gemma removed a protected numeric value")
            if token_count == 1:
                restored = restored.replace(token, value)
        return restored

    @staticmethod
    def _validate_correction(original: str, corrected: Any) -> None:
        """Reject empty, excessive, or number-changing model responses."""
        if not isinstance(corrected, str) or not corrected.strip():
            raise HuggingFaceGemmaError("Gemma returned empty text")
        original_length = len(original.strip())
        corrected_length = len(corrected.strip())
        if corrected_length < original_length * 0.25 or corrected_length > original_length * 2:
            raise HuggingFaceGemmaError("Gemma changed the OCR text length excessively")
        number_pattern = r"\d+(?:[.:/-]\d+)*"
        original_numbers = Counter(re.findall(number_pattern, original))
        corrected_numbers = Counter(re.findall(number_pattern, corrected))
        if (
            set(corrected_numbers) != set(original_numbers)
            or any(count > original_numbers[value] for value, count in corrected_numbers.items())
        ):
            raise HuggingFaceGemmaError("Gemma changed protected numeric values")
