import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.build_warehouse import SOURCES, build_warehouse


class WarehouseBuildTests(unittest.TestCase):
    def write_csv(self, folder, name, header, rows):
        with (folder / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(rows)

    def test_builds_raw_and_typed_curated_tables(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "sources"
            source.mkdir()
            database = root / "warehouse.sqlite"

            samples = {
                "company_data.csv": (["company_name", "world_rank", "headquarter", "market cap(Billion USD)", "business_sector"],
                                     [["Example Corp", "1", "USA", "1,250.50", "Technology"]]),
                "employee_details.csv": (["", "company", "department", "employee_id", "age", "age_when_joined", "years_in_the_company", "salary", "annual_bonus", "prior_years_experience", "full_time", "part_time", "contractor"],
                                         [["0", "Example Corp", "Engineering", "E1", "30", "25", "5", "80000", "5000", "2", "1", "0", "0"]]),
                "api_jobs.csv": (["slug", "company_name", "title", "description", "remote", "url", "tags", "job_types", "location", "created_at"],
                                 [["job-1", "Example Corp", "Engineer", "<p>Build</p>", "true", "https://example.test/job", "python", "full-time", "Remote", "2026-01-01"]]),
                "api_salaries.csv": (["id", "firstName", "lastName", "age", "job_title", "company_name", "department", "contract_end"],
                                     [["1", "Ada", "Lovelace", "36", "Engineer", "Example Corp", "Engineering", "03/27"]]),
                "job_openings.csv": (["title", "company_name", "location", "remote", "Count"], [["Engineer", "Example Corp", "Remote", "TRUE", "4"]]),
                "employment_trends.csv": (["country", "year", "employment_rate", "unemployment_rate"], [["Pakistan", "2026", "92.5", "7.5"]]),
                "students_grades.csv": (["student_name", "course_name", "grade"], [["Ada", "Data", "A"]]),
                "internship_placements.csv": (["student_name", "company_name", "position", "duration_months"], [["Ada", "Example Corp", "Intern", "3"]]),
                "top_skills.csv": (["skill_name", "total_employees"], [["python", "100"]]),
                "age_distribution_department.csv": (["department", "min_age", "max_age", "avg_age"], [["Engineering", "22", "50", "31.5"]]),
                "avg_salary_department.csv": (["department", "avg_salary"], [["Engineering", "80000"]]),
                "top_companies.csv": (["company_name", "total_employees"], [["Example Corp", "10"]]),
            }

            for filename in SOURCES:
                header, rows = samples[filename]
                self.write_csv(source, filename, header, rows)

            counts = build_warehouse(source, database)
            self.assertEqual(counts["company_data.csv"], 1)

            with sqlite3.connect(database) as connection:
                company = connection.execute(
                    "SELECT company_name, market_cap_billion_usd FROM dim_company"
                ).fetchone()
                self.assertEqual(company, ("Example Corp", 1250.5))

                employee = connection.execute(
                    "SELECT employee_id, age, salary FROM fact_employee"
                ).fetchone()
                self.assertEqual(employee, ("E1", 30, 80000.0))

                posting = connection.execute(
                    "SELECT title, remote FROM fact_job_posting"
                ).fetchone()
                self.assertEqual(posting, ("Engineer", 1))

                department = connection.execute(
                    "SELECT department, average_age, average_salary FROM fact_department_metric"
                ).fetchone()
                self.assertEqual(department, ("Engineering", 31.5, 80000.0))

                loaded = connection.execute("SELECT COUNT(*) FROM etl_run").fetchone()[0]
                self.assertEqual(loaded, len(SOURCES))

    def test_rebuild_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "sources"
            source.mkdir()
            for filename in SOURCES:
                self.write_csv(source, filename, ["sample_value"], [["one"], ["two"]])

            database = root / "warehouse.sqlite"
            build_warehouse(source, database)
            build_warehouse(source, database)

            with sqlite3.connect(database) as connection:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM raw_company_data").fetchone()[0], 2)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM etl_run").fetchone()[0], len(SOURCES))


if __name__ == "__main__":
    unittest.main()
