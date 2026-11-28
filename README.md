# Job Posting ETL Pipeline

<p align="center">
   <img src="assets/job_posting_ETL_pipeline_diagram.webp" alt="Pipeline diagram" width="560">
</p>

Analyzing skill demand across job postings requires a process for extracting skill mentions, standardizing them into analysis-ready forms, and storing the results to enable analysis across companies, locations, and skill categories.  

This `job-postings-analysis` project implements an **ETL pipeline** that:
1. **Extracts** highlighted skill phrases and job posting metadata (company, job title, location, etc.) from Word documents using **Python**.
2. **Transforms** raw skill mentions into standardized, taxonomy-aligned skills, classified by skill type, category, and subcategory, using an **Excel**-based standardization system. The workbook's named tables are subsequently extracted using Python.
3. **Loads** the data into an **SQL Server** database organized into two schemas:
   - `staging` preserves data from each load, enabling historical traceability and data-quality investigation; 
   - `core` stores the latest validated and standardized data in a normalized relational model with enforced relationships and constraints.

The repository includes a synthetic job posting dataset that is used in the default `demo` run mode. Users can also supply their own job posting dataset, complete the necessary skill standardization, and switch to `custom` mode by configuring the `PIPELINE_RUN_MODE` environment variable. Both modes are executed by a single orchestrator, `run_pipeline.py`, using mode-specific configuration, input data, and database targets.


To explore the full project documentation, visit my [portfolio website](https://sophiadassen.com/job-posting-ETL-pipeline/).



## Repository structure
The repository is organized into the following main directories:
- `data/`: Source documents used by the pipeline — synthetic job postings with highlighted skill mentions and the Excel skill standardization workbook. 
- `scripts/`: Python scripts for job posting extraction, skill standardization extraction, and pipeline orchestration.
- `sql/`: SQL scripts for database creation, schema definitions, and data loading.
```
job-postings-analysis/
│
├── data/
│   ├── source/
│   │   ├── annotated_job_postings_demo/
│   │   │   ├── ANN_JP_01_....docx
│   │   │   ├── ANN_JP_02_....docx
│   │   │   └── ...
│   │   ├── annotated_job_postings_custom/
│   │   │   └── Template_job_posting.dotx
│   │   ├── skill_standardization_system_demo.xlsx
│   │   └── skill_standardization_system_custom.xlsx
│   │
│   ├── extracted_demo/
│   └── extracted_custom/ 
│
├── scripts/
│   ├── extraction/
│   │   ├── job_posting_extraction.py
│   │   └── skill_standardization_system_extraction.py
│   └── setup/
│       └── run_pipeline.py
│
├── sql/
│   ├── schema/
│   │   ├── staging/
│   │   │   └── create_staging_tables.sql
│   │   ├── core/
│   │   │   └── create_core_tables.sql
│   │   └── create_schemas.sql
│   ├── load/
│   │   ├── load_staging_data.sql
│   │   └── load_core_tables.sql
│   ├── setup_database.sql
│   └── refresh_database.sql
│
├── assets/
│
├── .gitignore
├── config.py
├── README.md
└── requirements.txt
```

## Prerequisites 
The following software and tools are required to run the pipeline:
- Python 3.13
- Microsoft SQL Server (or SQL Server Express)
- Microsoft ODBC Driver for SQL Server
- SQL Server command-line utilities (`sqlcmd`)
- Microsoft Excel (required for refreshing the skill standardization workbook)

And, to add custom job postings:
- Microsoft Word 

## Installation
```bash
git clone https://github.com/Sophia-Dassen/job-postings-analysis.git
cd job-postings-analysis
```
Create a virtual environment:
```bash
python -m venv .venv  
```

Activate virtual environment:
```bash
# Windows (Command Prompt)
.venv\Scripts\activate.bat

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```
Install dependencies:
```bash
python -m pip install -r requirements.txt
```

## Configuration
The pipeline supports optional configuration settings through the use of environment variables.  
*Note:* The environment variables apply only to the terminal session in which they are set. When running the pipeline in a subsequent terminal session, the variables must be set again.
### Pipeline run mode 
Default: `demo`.  
The pipeline has two run modes: demo and custom. The default demo mode uses the included synthetic job posting dataset and outputs the results into the `JobPostingsAnalysis_Demo` database.  
Custom mode processes the job posting dataset provided by the user, with `JobPostingsAnalysis` as the target database. To run the pipeline in custom mode, configure the `PIPELINE_RUN_MODE` variable.
```bash
# Windows (Command Prompt)
set PIPELINE_RUN_MODE=custom

# Windows (PowerShell)
$env:PIPELINE_RUN_MODE = "custom"

# macOS / Linux
export PIPELINE_RUN_MODE="custom"
```

### SQL Server instance 
Default: `localhost\SQLEXPRESS`.  
To use a different SQL Server instance, configure the `SQL_SERVER` variable.
```bash
# Windows (Command Prompt)
set SQL_SERVER=server_name

# Windows (PowerShell)
$env:SQL_SERVER = "server_name"

# macOS / Linux
export SQL_SERVER="server_name"
```

### SQL Server authentication 
Default: Windows Authentication.  
The pipeline supports Windows Authentication and SQL Server Authentication. Windows Authentication is used by default.  
To use SQL Server Authentication instead, configure the `SQL_AUTH_MODE` and `SQL_USERNAME` variables. The user password is prompted interactively during program execution. 
```bash
# Windows (Command Prompt)
set SQL_AUTH_MODE=sql
set SQL_USERNAME=your_username

# Windows (PowerShell)
$env:SQL_AUTH_MODE = "sql"
$env:SQL_USERNAME = "your_username"

# macOS / Linux 
export SQL_AUTH_MODE="sql"
export SQL_USERNAME="your_username"
```

### ODBC driver 
Default: ODBC Driver 17 for SQL Server.  
To use a different installed driver, e.g. ODBC Driver 18 for SQL Server, configure the `SQL_ODBC_DRIVER` variable. 
```bash
# Windows (Command Prompt)
set SQL_ODBC_DRIVER=ODBC Driver 18 for SQL Server

# Windows (PowerShell)
$env:SQL_ODBC_DRIVER = "ODBC Driver 18 for SQL Server"

# macOS / Linux
export SQL_ODBC_DRIVER="ODBC Driver 18 for SQL Server"
```

To find the ODBC drivers installed on your system:
```bash
python -c "import pyodbc; print(pyodbc.drivers())"
```

## Adding custom job postings
To run the pipeline with your custom job postings, use the `Template_job_posting.dotx` file provided in `data/source/annotated_job_postings_custom/` to add your own input data.
  
Fill out the metadata header, by specifying **at least**:
- Job ID (unique job posting identifier)
- Company
- Job title

Paste the relevant job posting excerpts into the document body and highlight skill mentions according to the legend: use turquoise for hard skills and pink for soft skills. 
  
Maintain the template's metadata structure and highlighting system because `job_posting_extraction.py` relies on the predefined labels and formatting rules to process the documents.

*Note: User-provided job posting documents in `annotated_job_postings_custom/` are excluded from version control to protect copyrighted third-party content.*

## Running the pipeline
The pipeline can be run in either the default demo mode or in custom mode, after configuring `PIPELINE_RUN_MODE` to `custom`. Demo mode uses the synthetic job posting dataset included in the repository, while custom mode processes the job postings provided by the user. 
    
Both run modes use the same pipeline scripts, with mode-dependent configuration, input data, and database targets. To execute the pipeline, run the following command from the project root:
```bash
python -m scripts.setup.run_pipeline
```
<p align="center">
   <img src="assets/pipeline_run_modes.png" alt="Pipeline run modes" width="540">
</p>

### Manual intervention (if needed)
The pipeline has a single step that may require manual intervention, which is refreshing the Excel skill standardization workbook if it is not up-to-date. 
  
The workbook imports the extracted `skill_mentions.csv` and implements a system where each raw skill mention is mapped to a standardized skill, and every standardized skill is classified by skill type, category, and subcategory.   
  
If the source dataset is modified — new job postings are added or existing ones are modified — the workbook might contain an outdated `skill_mentions.csv`. In this case, the pipeline detects the discrepancy, pauses execution and prompts the user to refresh the relevant skill standardization workbook (demo or custom). Pipeline execution resumes once the workbook is up-to-date and passes freshness validation.

<p align="center">
   <img src="assets/manual_workbook_refresh.png" alt="Manual workbook refresh" width=540>
</p>

### Pipeline output
A successful run generates CSV files for the job posting metadata and skill mentions extracted from the job posting dataset, as well as for the standardized skill mappings, taxonomy, and classifications extracted from the skill standardization workbook. The output files are written to `data/extracted_demo/` or `data/extracted_custom/`, depending on the current run mode.  
  
The pipeline also creates or refreshes the corresponding SQL Server database (`JobPostingsAnalysis_Demo` or `JobPostingsAnalysis`) by loading the latest data.

## Example walkthrough
The following example traces a single, concrete skill mention flowing through the ETL pipeline. `PowerBI` is highlighted and extracted from `JP_27` along with the job posting’s metadata. It then enters the skill standardization workbook where it is mapped to the standardized skill `Power BI` and classified as a `hard` skill, belonging to the `Tool/Technology` category and the `Analytics/BI tool` subcategory.

The extracted datasets are first loaded into the SQL Server database’s `staging` schema, then validated and transformed into six relational tables in `core`. The resulting model provides a validated, consistent foundation for querying skill demand across job postings, companies, and skill classifications.

<p align="center">
   <img src="assets/full_ETL_pipeline_example.webp" alt="Example pipeline walkthrough" width=580>
</p>
