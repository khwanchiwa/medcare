# Refactor Summary

## What Changed

- Parser output is checked by deterministic validation before publication.
- Clean production output remains in `runtime/final_output/*.json`.
- Latest run output remains in `runtime/outputs/result.json`.
- Prompt templates were moved out of Python code into `prompts/`.

## Architecture Before

- OCR pipeline and output formatting were more tightly coupled.
- Post-processing logic was previously coupled to the pipeline.
- Debug artifacts were less clearly separated from approval traces.

## Architecture After

- `main.py` acts as CLI entry point.
- `core/ocr_pipeline.py` orchestrates stages.
- `core/validator.py` handles deterministic normalization and validation.
- `core/final_output_formatter.py` creates the web-ready JSON schema.
- `core/production_output.py` owns production output helpers and summary helpers.

## Files Added

- `prompts/appointment_prompt.txt`
- `prompts/medicine_prompt.txt`
- `docs/refactor_summary.md`

## Files Updated

- `core/validator.py`
- `core/ocr_pipeline.py`
- `core/production_output.py`
- `README.md`
- `docs/architecture.md`

## Files Retained

- `core/yolo_detector.py`
- `core/paddle_ocr.py`
- `core/document_classifier.py`
- `core/field_extractor.py`
- `core/validator.py`
- `core/final_output_formatter.py`
- `evaluation/*`
- `tools/*`

## Notes

- No OCR algorithm was changed.
- No YOLO model or PaddleOCR model was changed.
- Final web output schema remains the same.
- Debug traces include extraction and validation stages.
