import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from course_planner import CoursePlannerAPI
from course_planner.cli import main as cli_main
from course_planner.errors import PersistenceError
from course_planner.import_export import (catalog_from_json, catalog_to_json,
                                          courses_from_csv, courses_to_csv)
from course_planner.persistence import load_workspace, save_workspace
from course_planner.reporting import audit_report, catalog_report, plan_report
from course_planner.sample_data import build_sample_catalog, build_sample_workspace


class TestPersistence(unittest.TestCase):
    def test_workspace_round_trip(self):
        workspace = build_sample_workspace()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "workspace.json"
            save_workspace(path, workspace["catalog"], workspace["program"],
                           workspace["profile"], workspace["plan"], workspace["config"])
            loaded = load_workspace(path)
        self.assertEqual(len(loaded["catalog"]), len(workspace["catalog"]))
        self.assertEqual(loaded["program"].name, "BSc Computing")
        self.assertEqual(loaded["profile"].completed["CS101"], "A-")

    def test_load_missing_file(self):
        with self.assertRaises(PersistenceError):
            load_workspace("/nonexistent/definitely/missing.json")

    def test_load_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(PersistenceError):
                load_workspace(path)


class TestImportExport(unittest.TestCase):
    def test_csv_round_trip(self):
        catalog = build_sample_catalog()
        restored = courses_from_csv(courses_to_csv(catalog))
        self.assertEqual(restored.codes(), catalog.codes())
        self.assertEqual(restored.get("CS301").prerequisites, ("CS201", "CS202"))

    def test_json_round_trip(self):
        catalog = build_sample_catalog()
        restored = catalog_from_json(catalog_to_json(catalog))
        self.assertEqual(restored.codes(), catalog.codes())

    def test_csv_requires_header(self):
        with self.assertRaises(Exception):
            courses_from_csv("CS101,Intro\n")


class TestAPI(unittest.TestCase):
    def setUp(self):
        self.api = CoursePlannerAPI.demo()

    def test_demo_audit_and_plan(self):
        audit = self.api.audit()
        self.assertEqual(audit["earned_credits"], 12)
        result = self.api.generate_plan("Fall 2027")
        self.assertTrue(result["complete"])
        self.assertEqual(self.api.check_current_plan(), [])

    def test_search_and_course(self):
        self.assertEqual(self.api.search("algorithms")[0]["code"], "CS301")
        self.assertEqual(self.api.get_course("cs101")["code"], "CS101")

    def test_add_and_remove_course(self):
        self.api.add_course({"code": "GEOG101", "title": "Physical Geography",
                             "department": "Geography"})
        self.assertIn("GEOG101", [c["code"] for c in self.api.list_courses("Geography")])
        self.api.remove_course("GEOG101")
        self.assertNotIn("GEOG101", [c["code"] for c in self.api.list_courses()])

    def test_record_completion_updates_gpa(self):
        before = self.api.gpa()
        self.api.record_completion("CS102", "A")
        self.assertNotEqual(self.api.gpa(), before)

    def test_recommend_and_bottlenecks(self):
        self.assertTrue(self.api.recommend(limit=3))
        self.assertTrue(self.api.bottlenecks(limit=3))

    def test_reports_contain_headings(self):
        self.api.generate_plan("Fall 2027")
        self.assertIn("# Degree Plan", self.api.report("plan"))
        self.assertIn("# Course Catalog", self.api.report("catalog"))
        self.assertIn("# Degree Audit", self.api.report("audit"))

    def test_export_plan_csv(self):
        self.api.generate_plan("Fall 2027")
        text = self.api.export_plan_csv()
        self.assertIn("term,code,title,credits,status,grade", text)
        self.assertIn("CS102", text)

    def test_save_and_load_api(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ws.json"
            self.api.generate_plan("Fall 2027")
            self.api.save(path)
            loaded = CoursePlannerAPI.load(path)
        self.assertEqual(loaded.plan.codes(), self.api.plan.codes())


class TestReportingDirect(unittest.TestCase):
    def test_catalog_and_audit_reports(self):
        api = CoursePlannerAPI.demo()
        self.assertIn("Computing", catalog_report(api.catalog))
        audit = api.audit()
        self.assertIn("BSc Computing", audit["report"])
        api.generate_plan("Fall 2027")
        self.assertIn("Fall 2027", plan_report(api.plan, api.catalog))
        self.assertTrue(audit_report)  # imported symbol is callable


class TestCLI(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli_main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_demo_command(self):
        code, out, _ = self.run_cli(["demo"])
        self.assertEqual(code, 0)
        self.assertIn("Degree Plan", out)

    def test_search_command(self):
        code, out, _ = self.run_cli(["search", "algorithms"])
        self.assertEqual(code, 0)
        self.assertIn("CS301", out)

    def test_summary_is_json(self):
        code, out, _ = self.run_cli(["summary"])
        self.assertEqual(code, 0)
        self.assertGreater(json.loads(out)["course_count"], 20)

    def test_init_then_plan_from_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "ws.json")
            code, _, _ = self.run_cli(["init", path])
            self.assertEqual(code, 0)
            code, out, _ = self.run_cli(["--workspace", path, "plan",
                                         "--start", "Fall 2027"])
            self.assertEqual(code, 0)
            self.assertIn("Degree Plan", out)

    def test_unknown_course_returns_error_code(self):
        code, _, err = self.run_cli(["course", "ZZZ999"])
        self.assertEqual(code, 1)
        self.assertIn("Error", err)

    def test_complete_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "ws.json")
            self.run_cli(["init", path])
            code, out, _ = self.run_cli(["--workspace", path, "complete",
                                         "CS102", "A", "--save", path])
            self.assertEqual(code, 0)
            self.assertIn("Recorded CS102", out)


if __name__ == "__main__":
    unittest.main()
