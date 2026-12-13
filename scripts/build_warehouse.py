from __future__ import annotations

import argparse
import csv
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SOURCES = (
    "company_data.csv",
    "employee_details.csv",
    "api_jobs.csv",
    "api_salaries.csv",
    "job_openings.csv",
    "employment_trends.csv",
    "students_grades.csv",
    "internship_placements.csv",
    "top_skills.csv",
    "age_distribution_department.csv",
    "avg_salary_department.csv",
    "top_companies.csv",
)


def identifier(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip()).strip("_").lower()
    return value or "unnamed_column"


def read_source(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        original = reader.fieldnames or []
        selected = [(header, identifier(header)) for header in original if header and header.strip()]
        names = [name for _, name in selected]
        if len(names) != len(set(names)):
            raise ValueError(f"{path.name}: duplicate column names after normalization")
        rows = []
        for source_row in reader:
            rows.append({name: (source_row.get(header) or "").strip() for header, name in selected})
    return names, rows


def as_int(value: Any) -> int | None:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def as_float(value: Any) -> float | None:
    try:
        normalized = str(value).strip().replace(",", "").replace("$", "")
        return float(normalized) if normalized else None
    except (TypeError, ValueError):
        return None


def as_bool(value: Any) -> int | None:
    normalized = str(value).strip().lower()
    if normalized in {"true", "1", "yes", "y"}:
        return 1
    if normalized in {"false", "0", "no", "n"}:
        return 0
    return None


def insert_rows(connection: sqlite3.Connection, table: str, columns: list[str], rows: list[dict[str, str]]) -> None:
    connection.execute(f'DROP TABLE IF EXISTS "{table}"')
    definitions = ", ".join(f'"{column}" TEXT' for column in columns)
    connection.execute(f'CREATE TABLE "{table}" ({definitions})')
    if not rows:
        return
    names = ", ".join(f'"{column}"' for column in columns)
    placeholders = ", ".join("?" for _ in columns)
    values = [[row.get(column, "") for column in columns] for row in rows]
    connection.executemany(f'INSERT INTO "{table}" ({names}) VALUES ({placeholders})', values)


def build_curated_tables(connection: sqlite3.Connection, source_rows: dict[str, list[dict[str, str]]]) -> None:
    connection.executescript("""
        DROP TABLE IF EXISTS dim_company;
        DROP TABLE IF EXISTS fact_employee;
        DROP TABLE IF EXISTS fact_job_posting;
        DROP TABLE IF EXISTS fact_salary_record;
        DROP TABLE IF EXISTS fact_job_opening;
        DROP TABLE IF EXISTS fact_employment_trend;
        DROP TABLE IF EXISTS fact_student_grade;
        DROP TABLE IF EXISTS fact_internship_placement;
        DROP TABLE IF EXISTS dim_skill_demand;
        DROP TABLE IF EXISTS fact_department_metric;

        CREATE TABLE dim_company (
            company_name TEXT NOT NULL,
            world_rank INTEGER,
            headquarters TEXT,
            market_cap_billion_usd REAL,
            business_sector TEXT
        );
        CREATE TABLE fact_employee (
            employee_id TEXT,
            company_name TEXT,
            department TEXT,
            age INTEGER,
            age_when_joined INTEGER,
            years_in_company REAL,
            salary REAL,
            annual_bonus REAL,
            prior_years_experience REAL,
            full_time REAL,
            part_time REAL,
            contractor REAL
        );
        CREATE TABLE fact_job_posting (
            slug TEXT,
            company_name TEXT,
            title TEXT,
            description_html TEXT,
            remote INTEGER,
            url TEXT,
            tags TEXT,
            job_types TEXT,
            location TEXT,
            created_at TEXT
        );
        CREATE TABLE fact_salary_record (
            source_id TEXT,
            age INTEGER,
            job_title TEXT,
            company_name TEXT,
            department TEXT,
            contract_end TEXT
        );
        CREATE TABLE fact_job_opening (
            title TEXT,
            company_name TEXT,
            location TEXT,
            remote INTEGER,
            opening_count INTEGER
        );
        CREATE TABLE fact_employment_trend (
            country TEXT,
            year INTEGER,
            employment_rate REAL,
            unemployment_rate REAL
        );
        CREATE TABLE fact_student_grade (
            student_name TEXT,
            course_name TEXT,
            grade TEXT
        );
        CREATE TABLE fact_internship_placement (
            student_name TEXT,
            company_name TEXT,
            position TEXT,
            duration_months REAL
        );
        CREATE TABLE dim_skill_demand (
            skill_name TEXT,
            total_employees INTEGER
        );
        CREATE TABLE fact_department_metric (
            department TEXT,
            min_age INTEGER,
            max_age INTEGER,
            average_age REAL,
            average_salary REAL
        );
    """)

    def insert(table: str, columns: list[str], values: list[tuple[Any, ...]]) -> None:
        marks = ", ".join("?" for _ in columns)
        connection.executemany(f'INSERT INTO "{table}" VALUES ({marks})', values)

    insert("dim_company",
        ["company_name", "world_rank", "headquarters", "market_cap_billion_usd", "business_sector"],
        [(r.get("company_name"), as_int(r.get("world_rank")), r.get("headquarter"),
          as_float(r.get("market_cap_billion_usd")), r.get("business_sector"))
         for r in source_rows.get("company_data.csv", []) if r.get("company_name")])

    insert("fact_employee",
        ["employee_id", "company_name", "department", "age", "age_when_joined", "years_in_company",
         "salary", "annual_bonus", "prior_years_experience", "full_time", "part_time", "contractor"],
        [(r.get("employee_id"), r.get("company"), r.get("department"), as_int(r.get("age")),
          as_int(r.get("age_when_joined")), as_float(r.get("years_in_the_company")),
          as_float(r.get("salary")), as_float(r.get("annual_bonus")),
          as_float(r.get("prior_years_experience")), as_float(r.get("full_time")),
          as_float(r.get("part_time")), as_float(r.get("contractor")))
         for r in source_rows.get("employee_details.csv", [])])

    insert("fact_job_posting",
        ["slug", "company_name", "title", "description_html", "remote", "url", "tags", "job_types", "location", "created_at"],
        [(r.get("slug"), r.get("company_name"), r.get("title"), r.get("description"),
          as_bool(r.get("remote")), r.get("url"), r.get("tags"), r.get("job_types"),
          r.get("location"), r.get("created_at"))
         for r in source_rows.get("api_jobs.csv", [])])

    insert("fact_salary_record",
        ["source_id", "age", "job_title", "company_name", "department", "contract_end"],
        [(r.get("id"), as_int(r.get("age")), r.get("job_title"), r.get("company_name"),
          r.get("department"), r.get("contract_end"))
         for r in source_rows.get("api_salaries.csv", [])])

    insert("fact_job_opening",
        ["title", "company_name", "location", "remote", "opening_count"],
        [(r.get("title"), r.get("company_name"), r.get("location"), as_bool(r.get("remote")),
          as_int(r.get("count")))
         for r in source_rows.get("job_openings.csv", [])])

    insert("fact_employment_trend",
        ["country", "year", "employment_rate", "unemployment_rate"],
        [(r.get("country"), as_int(r.get("year")), as_float(r.get("employment_rate")),
          as_float(r.get("unemployment_rate")))
         for r in source_rows.get("employment_trends.csv", [])])

    insert("fact_student_grade", ["student_name", "course_name", "grade"],
        [(r.get("student_name"), r.get("course_name"), r.get("grade"))
         for r in source_rows.get("students_grades.csv", [])])

    insert("fact_internship_placement",
        ["student_name", "company_name", "position", "duration_months"],
        [(r.get("student_name"), r.get("company_name"), r.get("position"), as_float(r.get("duration_months")))
         for r in source_rows.get("internship_placements.csv", [])])

    insert("dim_skill_demand", ["skill_name", "total_employees"],
        [(r.get("skill_name"), as_int(r.get("total_employees")))
         for r in source_rows.get("top_skills.csv", [])])

    ages = {r.get("department"): r for r in source_rows.get("age_distribution_department.csv", [])}
    salaries = {r.get("department"): r for r in source_rows.get("avg_salary_department.csv", [])}
    departments = sorted(set(ages) | set(salaries))
    insert("fact_department_metric",
        ["department", "min_age", "max_age", "average_age", "average_salary"],
        [(department, as_int(ages.get(department, {}).get("min_age")),
          as_int(ages.get(department, {}).get("max_age")),
          as_float(ages.get(department, {}).get("avg_age")),
          as_float(salaries.get(department, {}).get("avg_salary")))
         for department in departments])


def build_warehouse(source_dir: Path, database_path: Path) -> dict[str, int]:
    source_dir = source_dir.resolve()
    database_path = database_path.resolve()
    missing = [name for name in SOURCES if not (source_dir / name).is_file()]
    if missing:
        raise FileNotFoundError("Missing source CSV files: " + ", ".join(missing))

    database_path.parent.mkdir(parents=True, exist_ok=True)
    source_rows: dict[str, list[dict[str, str]]] = {}
    counts: dict[str, int] = {}

    with sqlite3.connect(database_path) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("""
            CREATE TABLE IF NOT EXISTS etl_run (
                source_file TEXT PRIMARY KEY,
                row_count INTEGER NOT NULL,
                loaded_at_utc TEXT NOT NULL
            )
        """)
        connection.execute("DELETE FROM etl_run")
        for filename in SOURCES:
            columns, rows = read_source(source_dir / filename)
            table = "raw_" + identifier(Path(filename).stem)
            insert_rows(connection, table, columns, rows)
            source_rows[filename] = rows
            counts[filename] = len(rows)
            connection.execute(
                "INSERT INTO etl_run VALUES (?, ?, ?)",
                (filename, len(rows), datetime.now(timezone.utc).isoformat()),
            )

        build_curated_tables(connection, source_rows)
        connection.commit()

    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Career Path Optimization SQLite data warehouse.")
    parser.add_argument("--source-dir", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--database", type=Path, default=Path(__file__).resolve().parents[1] / "build" / "career_warehouse.sqlite")
    args = parser.parse_args()
    counts = build_warehouse(args.source_dir, args.database)
    print(f"Warehouse created: {args.database}")
    for filename, count in counts.items():
        print(f"{filename}: {count} rows")


if __name__ == "__main__":
    main()
