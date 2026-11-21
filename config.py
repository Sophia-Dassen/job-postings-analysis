import os
from pathlib import Path

PIPELINE_RUN_MODE = os.getenv("PIPELINE_RUN_MODE", "demo").strip().lower()

# Validate pipeline run mode
if PIPELINE_RUN_MODE not in {"custom", "demo"}:
    raise ValueError(
        f"Invalid PIPELINE_RUN_MODE: '{PIPELINE_RUN_MODE}'. Must be 'custom' or 'demo'."
    )


# Configure directories
if PIPELINE_RUN_MODE == "custom":
    INPUT_JP_DIR = Path(
        "data/source/annotated_job_postings_custom"
    )
    OUTPUT_DIR = Path("data/extracted_custom")
    SKILL_STANDARD_WORKBOOK_PATH = Path(
        "data/source/skill_standardization_pipeline_custom.xlsx"
    )
    DATABASE = "JobPostingsAnalysis"

else:
    INPUT_JP_DIR = Path(
        "data/source/annotated_job_postings_demo"
    )
    OUTPUT_DIR = Path("data/extracted_demo")
    SKILL_STANDARD_WORKBOOK_PATH = Path(
        "data/source/skill_standardization_pipeline_demo.xlsx"
    )
    DATABASE = "JobPostingsAnalysis_Demo"


JOB_POSTING_EXTRACT_SCRIPT = Path(
    "scripts/extraction/job_posting_extraction.py"
)

SKILL_STANDARDIZATION_EXTRACT_SCRIPT = Path(
    "scripts/extraction/skill_standardization_pipeline_extraction.py"
)
