"""
Extracts metadata and highlighted skill phrases from multiple annotated job postings.

This script loops over a directory of annotated job posting (.docx) files, extracts 
job posting metadata from the header, highlighted skill phrases (hard and soft) from 
the job posting body, then writes the results to two separate CSV files.

Input: 
- Directory containing annotated Word documents with a consistent structure: 
  job posting metadata in the header and highlighted skill phrases in the posting excerpt.

Output: 
- CSV file containing extracted job posting metadata with the fields: 
  [job_id, company, job_title, location, source_platform, original_url, date_collected]
- CSV file containing extracted skill occurrences with the fields:
  [job_id, extracted_skill, observed_skill_type]
- JSON file containing extraction run summary

Notes:
- Highlight color determines the observed skill classification (hard vs soft).
- Duplicate skills per job posting are not allowed (goal: tracking skill presence, 
  not skill-mention frequency).
- Files missing any required job posting metadata (as defined in the metadata schema) are 
  rejected and logged. 
"""

import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

from docx import Document
from docx.enum.text import WD_COLOR

# Add project root to Python module search path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    INPUT_JP_DIR,       # Directory containing annotated job postings (demo or custom)
    OUTPUT_DIR          # Directory containing extracted CSV and JSON files
)


# ==============================
# CONFIGURATION
# ==============================

# Output CSV files
JP_OUTPUT_PATH = OUTPUT_DIR / "extracted_job_posting_metadata.csv"
SKILL_OUTPUT_PATH = OUTPUT_DIR / "extracted_skills.csv"

# Extraction summary JSON
JOB_POSTING_EXTRACT_SUMMARY = OUTPUT_DIR / "job_posting_extraction_summary.json"


# ==============================
# SCHEMA DEFINITIONS
# ==============================

# --- JOB POSTING METADATA SCHEMA ---
# Schema for extracting and validating job posting metadata.
JP_METADATA_FIELDS = [
    {"source_label": "Job ID", "output_field": "job_id", "mandatory": True},
    {"source_label": "Company", "output_field": "company", "mandatory": True},
    {"source_label": "Job Title", "output_field": "job_title", "mandatory": True},
    {"source_label": "Location", "output_field": "location", "mandatory": False},
    {"source_label": "Source Platform", "output_field": "source_platform", "mandatory": False},
    {"source_label": "Original URL", "output_field": "original_url", "mandatory": False},
    {"source_label": "Date collected", "output_field": "date_collected", "mandatory": False}
]

# --- SKILL EXTRACTION SCHEMA ---
# Fields produced by the skill extraction process.
SKILL_OUTPUT_FIELDS = [
    "job_id", 
    "extracted_skill", 
    "observed_skill_type",
]

# Rules for mapping highlight colors in annotated documents to observed skill types.
COLOR_TO_SKILL_TYPE = {
    WD_COLOR.TURQUOISE: "hard",
    WD_COLOR.PINK: "soft",
}


# ==============================
# SUMMARY JSON OUTPUT
# ==============================

@dataclass
class JobPostingExtractionSummary:
    total_files: int
    successful_files: int
    rejected_files: int
    skills_extracted: int


# ==============================
# HELPER STRUCTURES
# ==============================

JP_LABELS_TO_FIELDS = {
    f["source_label"]: f["output_field"] for f in JP_METADATA_FIELDS
}

JP_REQUIRED_FIELDS = {
    f["output_field"] for f in JP_METADATA_FIELDS
    if f["mandatory"]
}

DERIVED_METADATA_FIELDS = [
    "city",
    "region",
    "country",
]

JP_OUTPUT_FIELDS = (
    [f["output_field"] for f in JP_METADATA_FIELDS]
    + DERIVED_METADATA_FIELDS
)


# ==============================
# FUNCTIONS
# ==============================

def extract_metadata(doc, filename):
    """Extract job posting metadata from a Word .docx file.

    Args:
        doc (docx.document.Document): Document object representing the contents of a Word job posting file 
        filename (str): The file name of the job posting Word document used for warning logging

    Returns:
        dict: Dictionary of output field (key) and extracted metadata (value) pairs
    """
    
    metadata: dict[str, str | None] = {field: None for field in JP_OUTPUT_FIELDS}

    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()

        for label, field in JP_LABELS_TO_FIELDS.items():
            label_prefix = f'{label}:'

            if text.startswith(label_prefix):
                value = text.removeprefix(label_prefix).strip()

                if metadata[field] is None:
                    metadata[field] = value
                else:
                    print(f"Warning: duplicate metadata '{field}' in {filename}")

                break # Stop looping over metadata labels if match is found and parse next paragraph
    
    # Parse location metadata
    (
        metadata["city"], 
        metadata["region"], 
        metadata["country"]
    ) = parse_location(metadata["location"], filename)

    return metadata


def parse_location(location, filename):
    """Parse location string into city, region, and country components.

    Supported location formats are:
    - City, Country
    - City, Region, Country
    """
    
    city = None
    region = None
    country = None

    if location is not None:
        parts = [part.strip() for part in location.split(",")]

        if len(parts) == 2:
            city = parts[0]
            country = parts[1]
        
        elif len(parts) == 3:
            city = parts[0]
            region = parts[1]
            country = parts[2]
        
        else:
            print(
                f"Failed to parse location: "
                f"'{location}' in {filename}"
            )

    return city, region, country


def get_missing_metadata(metadata):
    """Return a list of missing metadata fields in a job posting document."""
    return [
        field for field in JP_REQUIRED_FIELDS 
        if not metadata[field]
    ]


def extract_skills(doc, job_id):
    """Extract highlighted skill phrases from an annotated job posting (.docx) file.

    Args:
        doc (docx.document.Document): Document object representing the contents of a Word job posting file
        job_id (str): Job ID metadata of the job posting document

    Returns:
        list[dict]: Each dictionary contains keys ("job_id", "extracted_skill", "observed_skill_type")
    """

    skill_rows = []
    extracted_skills = set() # Track extracted (skill_text, observed_skill_type) pairs to prevent duplicates

    def add_skill_from_buffer(skill_buffer, observed_skill_type):
        skill_text = skill_buffer.strip()
        if skill_text and (skill_text, observed_skill_type) not in extracted_skills:
            skill_rows.append({
                "job_id": job_id, 
                "extracted_skill": skill_text, 
                "observed_skill_type": observed_skill_type
            })
            extracted_skills.add((skill_text, observed_skill_type))

    for paragraph in doc.paragraphs:
        skill_buffer = ""
        observed_skill_type = None
        prev_highlight_color = None

        for run in paragraph.runs:

            current_highlight_color = run.font.highlight_color
            
            # Highlighting stopped: extract skill from buffer
            if (
                current_highlight_color is None 
                and prev_highlight_color is not None
            ):
                add_skill_from_buffer(skill_buffer, observed_skill_type)
                skill_buffer = ""
                observed_skill_type = None
            
            # Highlight color changed (e.g. turquoise to pink without separating whitespace): extract previous skill
            elif (
                current_highlight_color is not None
                and prev_highlight_color is not None
                and current_highlight_color != prev_highlight_color
            ):
                add_skill_from_buffer(skill_buffer, observed_skill_type)
                skill_buffer = ""
                observed_skill_type = None

            # Collect highlighted text into buffer
            if current_highlight_color is not None:
                skill_buffer += run.text
                observed_skill_type = COLOR_TO_SKILL_TYPE.get(current_highlight_color, "invalid")

            prev_highlight_color = current_highlight_color

        # Extract skill from buffer if highlighting continues until the end of paragraph 
        add_skill_from_buffer(skill_buffer, observed_skill_type)
    
    return skill_rows


def log_extraction_summary(total_files, rejected_files, OUTPUT_FILE_ROWS):
    """Print extraction run summary log with extraction metrics, exceptions, and outputs.

    Args:
        total_files (int): Counter of total job posting files
        rejected_files (dict[str, str]): Mapping of rejected filename to rejection reason
        OUTPUT_FILE_ROWS (list[tuple[str, list]]): Mapping of output file paths to extracted rows
    """
    successful_files = total_files - len(rejected_files)

    total_skills = 0
    for file, rows in OUTPUT_FILE_ROWS:
        if file == SKILL_OUTPUT_PATH:
            total_skills = len(rows)

    DIVIDER = "-" * 50
    
    print("\n" + DIVIDER)
    print("Extraction run summary")
    print(f"Timestamp: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}")
    print(DIVIDER)

    print(f"Job postings processed : {successful_files} / {total_files}")
    print(f"Skills extracted       : {total_skills}")
    print(f"Rejected files         : {len(rejected_files)}")

    if rejected_files:
        print("\nRejected files:")
        for file, reason in rejected_files.items():
            print(f"- {file}")
            print(f"  Reason: {reason}")
    else:
        print("\nNo rejected files.")

    print("\nOutputs:")
    for path, rows in OUTPUT_FILE_ROWS:
        print(f"- {path} ({len(rows)} rows)")

    print(DIVIDER)


def write_csv(path: str, rows: list[dict], fieldnames: list[str]):
    """Write a list of dictionaries to a CSV file."""
    
    with open(path, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file, 
            fieldnames=fieldnames,
            extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(rows)


# ==============================
# PIPELINE EXECUTION
# ==============================

def main():

    # Lists for extracted job posting metadata and extracted skills
    all_jp_metadata_rows = []
    all_skill_rows = []

    # Helper structure mapping destination files to extracted rows 
    OUTPUT_FILE_ROWS = [
        (JP_OUTPUT_PATH, all_jp_metadata_rows), 
        (SKILL_OUTPUT_PATH, all_skill_rows)
    ]

    # Process only Word documents in directory
    job_posting_files = [
        filename for filename in os.listdir(INPUT_JP_DIR)
        if filename.lower().endswith(".docx")
    ]

    total_files = len(job_posting_files)
    rejected_files = {}


    # --- BATCH JOB POSTING PROCESSING --- 
    for filename in job_posting_files:
        
        # --- OPEN DOCUMENT ---
        doc_path = os.path.join(INPUT_JP_DIR, filename)
        doc = Document(doc_path)
        print(f'Processing file: {filename}')


        # --- EXTRACT JOB POSTING METADATA ---
        metadata = extract_metadata(doc, filename)


        # --- VALIDATE METADATA ---
        missing_metadata = get_missing_metadata(metadata)

        if missing_metadata:        
            rejected_files[filename] = (
                f"Missing required metadata: {', '.join(missing_metadata)}"
            )
            print(f"Failed to process file due to missing metadata: {', '.join(missing_metadata)}")
            continue # Proceed to next job posting
        
        all_jp_metadata_rows.append(metadata)


        # --- EXTRACT SKILLS ---
        skills = extract_skills(doc, metadata["job_id"])
        all_skill_rows.extend(skills)


    # --- WRITE EXTRACTED ROWS TO CSV FILES ---
    write_csv(str(JP_OUTPUT_PATH), all_jp_metadata_rows, JP_OUTPUT_FIELDS)
    write_csv(str(SKILL_OUTPUT_PATH), all_skill_rows, SKILL_OUTPUT_FIELDS)


    # --- FINAL EXTRACTION SUMMARY LOGGING ---
    log_extraction_summary(
        total_files, 
        rejected_files, 
        OUTPUT_FILE_ROWS
    )

    summary = JobPostingExtractionSummary(
        total_files=total_files,
        successful_files=len(all_jp_metadata_rows),
        rejected_files=len(rejected_files),
        skills_extracted=len(all_skill_rows),
    )

    with open(
        JOB_POSTING_EXTRACT_SUMMARY,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(asdict(summary), file, indent=4)

    return 0


if __name__ == "__main__":
    sys.exit(main())
