# Career Path Optimization Data Warehouse

This repository contains the deliverables for a career-path and employment-data warehouse project. The current GitHub snapshot is an artifact-oriented submission: source datasets, an Excel workbook, a PowerPoint presentation, and a PDF project report.

## Repository contents

| File group | Purpose |
|---|---|
| `company_data.csv`, `top_companies.csv` | Company profiles, rankings, and sector information |
| `employee_details.csv`, `company_employee.xlsx` | Employee and company/employee records |
| `age_distribution_department.csv`, `avg_salary_department.csv` | Department-level workforce and salary summaries |
| `api_jobs.csv`, `api_salaries.csv` | Job and salary records |
| `job_openings.csv`, `employment_trends.csv` | Openings and employment trend data |
| `internship_placements.csv`, `students_grades.csv` | Student outcomes and placement data |
| `top_skills.csv` | Skills demand / ranking data |
| `dwh.pptx` | Presentation deliverable |
| `Project Report.pdf` | Written project report |

## Working with the CSV files

The datasets can be opened with Excel, LibreOffice, Python pandas, or any CSV-compatible tool. For example:

```python
import pandas as pd

jobs = pd.read_csv("api_jobs.csv")
print(jobs.head())
print(jobs.columns.tolist())
```

Some columns contain HTML descriptions, list-like text, comma-containing values, or dates encoded as strings. Preserve CSV quoting when importing and define explicit parsing/normalization rules before joining datasets.

## Rebuild the data warehouse

The repository now includes a dependency-free Python ETL pipeline that loads all 12 CSV sources into raw SQLite tables and builds typed analytical tables.

Requirements: Python 3.10 or newer. No third-party packages are required.

```bash
python scripts/build_warehouse.py
```

By default, the database is written to `build/career_warehouse.sqlite`. Choose another output location with:

```bash
python scripts/build_warehouse.py --database /path/to/career_warehouse.sqlite
```

The warehouse includes company, employee, job-posting, salary, job-opening, employment-trend, student-grade, internship, skill-demand, and department-metric tables. The `etl_run` table records source row counts and UTC load timestamps. Raw source tables are retained alongside the curated tables.

Run the ETL tests with:

```bash
python -m unittest discover -s tests -p 'test_warehouse.py' -v
```

The pipeline is repeatable: each run replaces its raw and curated tables rather than appending duplicate rows.

## Reproducibility status

The repository currently contains data and presentation/report artifacts, but no checked-in ETL pipeline, warehouse schema, transformation scripts, or automated data-quality tests are visible at the repository root. Therefore, this README does not claim that the warehouse can be rebuilt end-to-end from code. Adding the source-to-target mappings, schema, transformation steps, and validation queries would make the project substantially easier to reproduce and assess.

## Data provenance

Review the project report and document the source, extraction date, license, and refresh cadence for each dataset before redistributing or using the records for decisions. Treat the included data as project/demo data until its provenance and permitted use are confirmed.

## License

No license file is currently included. All rights remain with the repository owner unless a license is added.
