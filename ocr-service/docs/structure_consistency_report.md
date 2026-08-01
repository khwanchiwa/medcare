# Structure Consistency Report

## 1. Current Project Structure
- Total files scanned: `109`
- Runtime debug files: `28`
- Runtime output files: `9`

## 2. Expected Project Structure
```text
PJ_OCR69/
├── core/
├── extractors/
├── evaluation/
│   ├── appointment/
│   │   ├── images/
│   │   ├── ground_truth/
│   │   ├── predictions/
│   │   └── reports/
│   ├── medicine/
│   │   ├── images/
│   │   ├── ground_truth/
│   │   ├── predictions/
│   │   └── reports/
│   ├── prepare_dataset.py
│   ├── validate_dataset.py
│   ├── evaluate.py
│   └── run_detection_ocr_report.py
├── models/
│   ├── yolo/best.pt
│   └── paddle/
├── runtime/
│   ├── debug/
│   ├── outputs/
│   └── logs/
├── reports/
├── tools/
├── docs/
├── archive/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-docker.txt
├── README.md
└── main.py
```

## 3. Dataset Location
- Appointment images missing: 25
- Appointment ground truth missing: 25
- Medicine images missing: 25
- Medicine ground truth missing: 25

## 4. Docker Path Consistency
- Docker issues: 1
- `docker-compose.yml missing volume mount .:/app`

## 5. Broken or Outdated Path References
- Broken references: 57
- `file`: `main.py`, `reference`: `debug/`
- `file`: `main.py`, `reference`: `evaluation/appointment/images/A01.jpg`
- `file`: `main.py`, `reference`: `outputs/`
- `file`: `Dockerfile`, `reference`: `app/.mplconfig`
- `file`: `Dockerfile`, `reference`: `app/.paddlex`
- `file`: `Dockerfile`, `reference`: `app/requirements-docker.txt`
- `file`: `Dockerfile`, `reference`: `download.pytorch.org/whl/cpu`
- `file`: `Dockerfile`, `reference`: `var/lib/apt/lists`
- `file`: `docker-compose.yml`, `reference`: `-google/gemma-3-4b-it`
- `file`: `docker-compose.yml`, `reference`: `8001/health/ready`
- `file`: `README.md`, `reference`: `evaluation/evaluation_report.json`
- `file`: `README.md`, `reference`: `health/ready`
- `file`: `README.md`, `reference`: `ocr/process`
- `file`: `tools/project_audit.py`, `reference`: `Debug/Cache`
- `file`: `tools/project_audit.py`, `reference`: `archive/legacy`
- `file`: `tools/project_audit.py`, `reference`: `debug/`
- `file`: `tools/project_audit.py`, `reference`: `docs/project_cleanup_report.md`
- `file`: `tools/project_audit.py`, `reference`: `docs/project_file_inventory.json`
- `file`: `tools/project_audit.py`, `reference`: `evaluation/appointment/predictions`
- `file`: `tools/project_audit.py`, `reference`: `evaluation/appointment/reports`
- `file`: `tools/project_audit.py`, `reference`: `evaluation/dataset_validation_report.json`
- `file`: `tools/project_audit.py`, `reference`: `evaluation/evaluation_report.json`
- `file`: `tools/project_audit.py`, `reference`: `evaluation/medicine/predictions`
- `file`: `tools/project_audit.py`, `reference`: `evaluation/medicine/reports`
- `file`: `tools/project_audit.py`, `reference`: `evaluation/prepare_dataset.py`
- `file`: `tools/project_audit.py`, `reference`: `evaluation/report.json`
- `file`: `tools/project_audit.py`, `reference`: `evaluation/summary_report.json`
- `file`: `tools/project_audit.py`, `reference`: `evaluation/validate_dataset.py`
- `file`: `tools/project_audit.py`, `reference`: `legacy/sample`
- `file`: `tools/project_audit.py`, `reference`: `outputs/`
- `file`: `tools/project_audit.py`, `reference`: `outputs/result.json`
- `file`: `tools/structure_audit.py`, `reference`: `Files/Directories`
- `file`: `tools/structure_audit.py`, `reference`: `archive/legacy`
- `file`: `tools/structure_audit.py`, `reference`: `archive/legacy/visual_tools`
- `file`: `tools/structure_audit.py`, `reference`: `debug/`
- `file`: `tools/structure_audit.py`, `reference`: `debug/output/report`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/*/predictions`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/*/reports`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/appointment/images/A01.jpg`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/appointment/predictions`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/appointment/reports`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/batch_report.json`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/dataset_validation_report.json`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/detection_ocr_report.json`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/detection_ocr_report.md`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/evaluation_report.json`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/medicine/predictions`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/medicine/reports`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/prepare_dataset.py`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/report.json`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/run_detection_ocr_report.py`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/summary_report.json`
- `file`: `tools/structure_audit.py`, `reference`: `evaluation/validate_dataset.py`
- `file`: `tools/structure_audit.py`, `reference`: `legacy/sample`
- `file`: `tools/structure_audit.py`, `reference`: `outputs/`
- `file`: `tools/structure_audit.py`, `reference`: `something/file.ext`
- `file`: `tools/structure_audit.py`, `reference`: `yolo/best.pt`

### Outdated References
- `file`: `README.md`, `reference`: `data/test_images`, `note`: `legacy sample path; quick test should prefer evaluation/*/images/`

## 6. Files/Directories That Should Be Kept
- `core/`
- `extractors/`
- `evaluation/*/images/`
- `evaluation/*/ground_truth/`
- `models/yolo/best.pt`
- `models/paddle/`
- `main.py`
- `requirements.txt`
- `requirements-docker.txt`

## 7. Files/Directories That Should Be Ignored
- `debug/`
- `outputs/`
- `runtime/debug/`
- `runtime/final_output/`
- `runtime/outputs/`
- `runtime/logs/`
- `evaluation/*/predictions/`
- `evaluation/*/reports/`
- `evaluation/summary_report.json`
- `evaluation/evaluation_report.json`
- `evaluation/dataset_validation_report.json`
- `evaluation/report.json`
- `evaluation/batch_report.json`
- `evaluation/detection_ocr_report.json`
- `evaluation/detection_ocr_report.md`
- `archive/legacy/visual_tools/`

## 8. Files/Directories That Should Be Archived
- `archive/legacy/`
- `legacy sample reference paths in docs and Docker`
- `old accidental files if any appear again, e.g. *.pymv / *.pytouch`

## 9. Recommended Commands
```bash
python tools/structure_audit.py
docker compose build
docker compose run --rm ocr python main.py evaluation/appointment/images/A01.jpg
docker compose run --rm ocr python evaluation/run_detection_ocr_report.py
python evaluation/validate_dataset.py
python evaluation/evaluate.py
```

## 10. Safe Cleanup Plan
1. Keep `evaluation/*/images/` and `evaluation/*/ground_truth/` as benchmark data.
2. Keep `data/test_images/` only as legacy/sample input; do not use it as the primary quick-test path.
3. Ignore generated debug/output/report files in Git.
4. Archive legacy or accidental files instead of deleting them.
5. Re-run the audit after any cleanup change.

## Inventory Notes
- Sample input files: `2`
- Archive files: `0`
- Generated debug files: `28`
- Generated output files: `9`