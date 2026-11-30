import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.config import ROOT, Settings
from api.main import create_app

HEADER = "booking_id,guest_name,date,activity,dives,minutes_per_dive,course_day,amount,notes\n"
GOOD_CSV = (
    HEADER
    + "B1,Ana Silva,2026-11-30,FUN,2,,,7000,first\n"
    + "B1,Ben Silva,2026-11-30,FUN,2,,,7000,\n"
    + "B2,Cleo Park,2026-11-30,DSD_1x40,,,,,pays on arrival\n"
    + "B3,Dev Rao,2026-12-01,FUN,2,,,7000,next day\n"
)
SAMPLES = [ROOT / "data" / "sample_bookings.csv", ROOT / "data" / "sample_razorpay.csv"]


def digest(paths):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def upload(content: str | bytes, name: str = "bookings.csv"):
    data = content.encode() if isinstance(content, str) else content
    return {"file": (name, data, "text/csv")}


class ApiTestCase(unittest.TestCase):
    rules_path: Path | None = None

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        kwargs = {"data_dir": Path(self.tmp.name)}
        if self.rules_path:
            kwargs["rules_path"] = self.rules_path
        self.client = TestClient(create_app(Settings(**kwargs)), raise_server_exceptions=False)

    def generate(self, csv: str = GOOD_CSV, day: str = "2026-11-30", **extra):
        return self.client.post("/api/plans/generate", data={"dive_date": day, **extra}, files=upload(csv))


class HealthAndStaffTest(ApiTestCase):
    def test_should_report_healthy(self):
        r = self.client.get("/api/health")

        self.assertEqual((r.status_code, r.json()["status"]), (200, "ok"))

    def test_should_return_parv_and_jake_as_regular_staff_from_the_config(self):
        body = self.client.get("/api/staff").json()

        self.assertEqual([(s["name"], s["role"], s["kind"]) for s in body["regular"]],
                         [("Parv", "INSTRUCTOR", "regular"), ("Jake", "INSTRUCTOR", "regular")])
        self.assertNotIn("Abhinav", self.client.get("/api/staff").text)
        self.assertEqual(body["additional"], [])
        self.assertEqual(body["roles"], ["INSTRUCTOR", "DIVEMASTER", "FUN_DIVE_STAFF"])

    def test_should_add_and_list_additional_staff_exactly_as_entered(self):
        r = self.client.post("/api/staff", json={"name": "  Mira   Das ", "role": "DIVEMASTER"})
        listed = self.client.get("/api/staff").json()["additional"]

        self.assertEqual(r.status_code, 201)
        self.assertEqual([(s["name"], s["role"], s["low_air_consumption"]) for s in listed],
                         [("Mira Das", "DIVEMASTER", False)])

    def test_should_reject_invalid_staff(self):
        cases = [
            {"name": "Mira", "role": "CAPTAIN"},
            {"name": "   ", "role": "INSTRUCTOR"},
            {"name": "Freelance Instructor 9", "role": "INSTRUCTOR"},
            {"name": "A,B", "role": "INSTRUCTOR"},
            {"role": "INSTRUCTOR"},
        ]
        for body in cases:
            with self.subTest(body=body):
                r = self.client.post("/api/staff", json=body)
                self.assertEqual(r.status_code, 422)
                self.assertTrue(r.json()["detail"]["problems"])

    def test_should_reject_a_name_that_matches_regular_or_existing_staff(self):
        self.client.post("/api/staff", json={"name": "Mira", "role": "INSTRUCTOR"})

        for name in ("parv", "JAKE", "mira"):
            with self.subTest(name=name):
                r = self.client.post("/api/staff", json={"name": name, "role": "INSTRUCTOR"})
                self.assertEqual(r.status_code, 409)

    def test_should_remove_only_additional_staff(self):
        staff_id = self.client.post("/api/staff", json={"name": "Mira", "role": "INSTRUCTOR"}).json()["id"]

        self.assertEqual(self.client.delete(f"/api/staff/{staff_id}").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/staff/{staff_id}").status_code, 404)
        self.assertEqual(self.client.delete("/api/staff/Parv").status_code, 404)


class BookingPreviewTest(ApiTestCase):
    def preview(self, content, day="2026-11-30", name="bookings.csv"):
        return self.client.post("/api/bookings/preview", data={"dive_date": day}, files=upload(content, name))

    def test_should_preview_rows_and_summarise_the_selected_date(self):
        body = self.preview(GOOD_CSV).json()

        self.assertEqual(body["missing_required_columns"], [])
        self.assertEqual(body["summary"], {"total_rows": 4, "valid_for_date": 3, "invalid": 0, "other_dates": 1,
                                           "bookings_for_date": 2, "guests_for_date": 3,
                                           "underwater_minutes_for_date": 80 + 80 + 40})
        self.assertEqual([r["status"] for r in body["rows"]], ["valid", "valid", "valid", "other_date"])
        self.assertTrue(body["can_generate"])
        self.assertEqual(body["dates_found"], ["2026-11-30", "2026-12-01"])

    def test_should_flag_a_row_without_an_amount(self):
        rows = self.preview(GOOD_CSV).json()["rows"]

        self.assertEqual([r["missing_amount"] for r in rows], [False, False, True, False])

    def test_should_highlight_invalid_rows_with_line_numbers_and_reasons(self):
        csv = (HEADER + "B1,Ana,2026-11-30,UNKNOWN_ACTIVITY,,,,,\nB2,Ben,30/11/2026,FUN,,,,,\nB3,,2026-11-30,FUN,,,,,\n"
               "B4,Cleo,2026-11-30,FUN,3,,,,\nB5,Dev,2026-11-30,FUN,2,,,,\n")
        body = self.preview(csv).json()

        invalid = {r["line"]: r["problems"] for r in body["rows"] if r["status"] == "invalid"}
        self.assertEqual(sorted(invalid), [2, 3, 4, 5])
        self.assertIn("UNKNOWN_ACTIVITY", invalid[2][0])
        self.assertIn("30/11/2026", invalid[3][0])
        self.assertEqual(body["summary"]["invalid"], 4)
        self.assertEqual(body["summary"]["guests_for_date"], 1)
        self.assertTrue(body["can_generate"])

    def test_should_report_missing_required_columns(self):
        r = self.preview("booking_id,guest_name,activity\nB1,Ana,FUN\n")
        body = r.json()

        self.assertEqual(r.status_code, 200)
        self.assertEqual(body["missing_required_columns"], ["date"])
        self.assertFalse(body["can_generate"])
        self.assertEqual(body["rows"][0]["status"], "invalid")

    def test_should_not_allow_generation_when_no_booking_matches_the_date(self):
        body = self.preview(GOOD_CSV, day="2027-01-01").json()

        self.assertFalse(body["can_generate"])
        self.assertEqual(body["summary"]["other_dates"], 4)

    def test_should_report_a_header_only_file(self):
        body = self.preview(HEADER).json()

        self.assertIn("The booking file has no booking rows.", body["file_problems"])
        self.assertFalse(body["can_generate"])

    def test_should_reject_invalid_uploads(self):
        cases = {
            "wrong extension": (GOOD_CSV, "bookings.xlsx", 400),
            "empty file": ("", "bookings.csv", 400),
            "whitespace only": ("  \n ", "bookings.csv", 400),
            "binary content": (b"PK\x03\x04\x00\x00binary", "bookings.csv", 400),
            "not utf-8": ("booking_id,guest_name\nB1,Zoë\n".encode("latin-1"), "bookings.csv", 400),
        }
        for label, (content, name, status) in cases.items():
            with self.subTest(label):
                r = self.preview(content, name=name)
                self.assertEqual(r.status_code, status)
                self.assertTrue(r.json()["detail"]["message"])

    def test_should_reject_a_file_over_the_size_limit(self):
        big = HEADER + ("B1,Ana,2026-11-30,FUN,,,,,\n" * 100_000)
        r = self.preview(big)

        self.assertEqual(r.status_code, 413)

    def test_should_reject_a_missing_file_a_bad_date_and_a_bad_source(self):
        no_file = self.client.post("/api/bookings/preview", data={"dive_date": "2026-11-30"})
        bad_date = self.preview(GOOD_CSV, day="30-11-2026")
        impossible = self.preview(GOOD_CSV, day="2026-02-30")
        bad_source = self.client.post("/api/bookings/preview", data={"dive_date": "2026-11-30", "source": "ftp"})

        self.assertEqual([no_file.status_code, bad_date.status_code, impossible.status_code, bad_source.status_code],
                         [400, 422, 422, 422])
        self.assertIn("YYYY-MM-DD", bad_date.json()["detail"]["message"])

    def test_should_preview_the_sample_file_only_when_asked(self):
        body = self.client.post("/api/bookings/preview", data={"dive_date": "2026-11-30", "source": "sample"}).json()

        self.assertIn("sample data", body["file_name"])
        self.assertEqual(body["summary"]["guests_for_date"], 10)


class PlanGenerationTest(ApiTestCase):
    def test_should_generate_an_approved_plan_from_an_upload(self):
        r = self.generate()
        plan = r.json()

        self.assertEqual(r.status_code, 201)
        self.assertTrue(plan["approved"])
        self.assertTrue(plan["validation"]["mandatory_passed"])
        self.assertEqual((plan["source"], plan["source_name"]), ("upload", "bookings.csv"))
        self.assertEqual(plan["summary"]["total_guests"], 3)
        self.assertEqual(len(plan["batches"]), 4)
        self.assertEqual([b["site"] for b in plan["batches"]], ["Site A", "Site A", "Site B", "Site B"])
        self.assertEqual(plan["unscheduled"], [])

    def test_should_assign_both_dives_of_a_fun_group_to_one_leader_at_a_then_b(self):
        plan = self.generate().json()
        dives = [(b["number"], b["site"], g["dive_number"], g["leader"])
                 for b in plan["batches"] for g in b["groups"] if g["activity_code"] == "FUN"]

        self.assertEqual([d[2] for d in dives], [1, 2])
        self.assertEqual({d[3] for d in dives}, {dives[0][3]})
        self.assertEqual([d[1] for d in dives], ["Site A", "Site B"])
        self.assertGreaterEqual(dives[1][0] - dives[0][0], 2)

    def test_should_report_summary_staff_and_logistics_from_the_engine(self):
        plan = self.generate().json()

        self.assertEqual(plan["summary"]["total_underwater_minutes"], 80 + 80 + 40)
        self.assertEqual({s["name"] for s in plan["staff"] if s["kind"] == "regular"}, {"Parv", "Jake"})
        self.assertEqual(plan["logistics"]["emergency_spares"], 3)
        self.assertEqual(plan["logistics"]["routine_cylinders"],
                         plan["logistics"]["guest_cylinders"] + plan["logistics"]["staff_cylinders"])
        self.assertEqual(len(plan["safety_checklist"]), 11)
        self.assertEqual(len(plan["validation"]["checks"]), 15)

    def test_should_generate_from_the_sample_file_and_label_it_as_sample_data(self):
        r = self.client.post("/api/plans/generate", data={"dive_date": "2026-11-30", "source": "sample"})
        plan = r.json()
        report = self.client.get(f"/api/plans/{plan['id']}/report").json()["markdown"]

        self.assertEqual((r.status_code, plan["source"], plan["summary"]["total_guests"]), (201, "sample", 10))
        self.assertIn("sample data", report)

    def test_should_return_the_saved_plan_report_and_list(self):
        plan = self.generate().json()
        fetched = self.client.get(f"/api/plans/{plan['id']}")
        report = self.client.get(f"/api/plans/{plan['id']}/report").json()
        listed = self.client.get("/api/plans").json()

        self.assertEqual(fetched.json()["id"], plan["id"])
        self.assertEqual(report["file_name"], "flyingfish-plan-2026-11-30.md")
        self.assertTrue(report["markdown"].startswith("# Daily Boat Operations Plan"))
        self.assertEqual(report["formats"], ["markdown"])
        self.assertEqual((listed["total"], listed["items"][0]["id"], listed["items"][0]["approved"]),
                         (1, plan["id"], True))

    def test_should_return_404_for_an_unknown_or_malformed_plan_id(self):
        for plan_id in ("0" * 32, "..", "not-an-id", "%2e%2e%2fsecret"):
            for suffix in ("", "/report"):
                with self.subTest(plan_id=plan_id, suffix=suffix):
                    self.assertEqual(self.client.get(f"/api/plans/{plan_id}{suffix}").status_code, 404)

    def test_should_reject_invalid_dates(self):
        for day in ("", "tomorrow", "2026-13-01", "2026-02-30", "30/11/2026", "2026-11-30T10:00"):
            with self.subTest(day=day):
                r = self.generate(day=day)
                self.assertEqual(r.status_code, 422)
                self.assertIn("YYYY-MM-DD", r.json()["detail"]["message"])

    def test_should_reject_a_file_with_no_bookings_for_the_date(self):
        r = self.generate(day="2027-01-01")

        self.assertEqual(r.status_code, 422)
        self.assertIn("2027-01-01", r.json()["detail"]["message"])

    def test_should_reject_a_file_missing_required_columns(self):
        r = self.generate("booking_id,guest_name,activity\nB1,Ana,FUN\n")

        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.json()["detail"]["problems"], ["date"])

    def test_should_reject_a_missing_upload_and_unknown_staff_ids(self):
        no_file = self.client.post("/api/plans/generate", data={"dive_date": "2026-11-30"})
        unknown = self.generate(staff_ids=["f" * 32])

        self.assertEqual((no_file.status_code, unknown.status_code), (400, 422))

    def test_should_use_a_selected_additional_staff_member_only_when_selected(self):
        csv = HEADER + "".join(f"B{i},Guest {i},2026-11-30,DSD_1x40,,,,,\n" for i in range(1, 8))
        staff_id = self.client.post("/api/staff", json={"name": "Mira", "role": "INSTRUCTOR"}).json()["id"]

        without = self.generate(csv).json()
        with_mira = self.generate(csv, staff_ids=[staff_id]).json()

        self.assertNotIn("Mira", [s["name"] for s in without["staff"]])
        mira = next(s for s in with_mira["staff"] if s["name"] == "Mira")
        self.assertEqual((mira["kind"], mira["role"]), ("additional", "INSTRUCTOR"))
        self.assertEqual(mira["underwater_minutes"], 40)
        self.assertEqual((without["summary"]["freelancers_required"], with_mira["summary"]["freelancers_required"]),
                         (1, 0))

    def test_should_keep_the_scheduler_in_charge_of_who_is_assigned(self):
        plan = self.generate().json()
        assigned = {g["leader"] for b in plan["batches"] for g in b["groups"]}
        working = {s["name"] for s in plan["staff"] if s["batches"]}

        self.assertTrue(assigned <= working)


class MandatoryFailureTest(ApiTestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        text = (ROOT / "config" / "rules.toml").read_text()
        assert "target_underwater_minutes = 120" in text
        cls.rules_path = Path(cls.dir.name) / "rules.toml"
        cls.rules_path.write_text(text.replace("target_underwater_minutes = 120", "target_underwater_minutes = 30"))

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def test_should_not_approve_a_plan_when_a_mandatory_check_fails(self):
        r = self.generate()
        plan = r.json()
        failed = [c for c in plan["validation"]["checks"] if c["level"] == "mandatory" and not c["passed"]]

        self.assertEqual(r.status_code, 201)
        self.assertFalse(plan["approved"])
        self.assertFalse(plan["validation"]["mandatory_passed"])
        self.assertEqual(plan["validation"]["mandatory_failed"], len(failed))
        self.assertTrue(failed)
        self.assertTrue(all(c["problems"] for c in failed))

    def test_should_list_unscheduled_guests_with_the_reason(self):
        plan = self.generate().json()

        self.assertGreater(plan["summary"]["guests_not_scheduled"], 0)
        self.assertTrue(all(u["guests"] and "30-minute" in u["reason"] for u in plan["unscheduled"]))
        every_guest_check = next(c for c in plan["validation"]["checks"] if c["sop"] == "SOP 1-2")
        self.assertFalse(every_guest_check["passed"])

    def test_should_keep_the_failed_status_when_the_plan_is_fetched_later(self):
        plan_id = self.generate().json()["id"]

        self.assertFalse(self.client.get(f"/api/plans/{plan_id}").json()["approved"])
        self.assertFalse(self.client.get("/api/plans").json()["items"][0]["approved"])


class SafetyTest(ApiTestCase):
    def temp_uploads(self):
        return set(Path(tempfile.gettempdir()).glob("ff-upload-*"))

    def test_should_delete_temporary_upload_files_after_success_and_failure(self):
        before = self.temp_uploads()
        self.generate()
        self.generate("booking_id,guest_name,activity\nB1,Ana,FUN\n")
        self.generate(day="2027-01-01")
        self.client.post("/api/bookings/preview", data={"dive_date": "2026-11-30"}, files=upload(GOOD_CSV))

        self.assertEqual(self.temp_uploads(), before)

    def test_should_delete_the_temporary_file_even_when_planning_crashes(self):
        before = self.temp_uploads()
        with patch("api.routes.plans.generate_plan", side_effect=RuntimeError(f"boom at {ROOT}/secret.py")):
            with self.assertLogs("flyingfish.api", level="ERROR"):
                r = self.generate()

        self.assertEqual(r.status_code, 500)
        self.assertEqual(r.json()["detail"]["message"], "Something went wrong on the server. Nothing was saved.")
        self.assertNotIn(str(ROOT), r.text)
        self.assertNotIn("boom", r.text)
        self.assertEqual(self.temp_uploads(), before)

    def test_should_not_expose_filesystem_paths_in_responses(self):
        plan = self.generate().json()
        responses = [
            self.client.get("/api/staff").text,
            self.client.get("/api/settings").text,
            self.client.get("/api/plans").text,
            self.client.get(f"/api/plans/{plan['id']}").text,
            self.client.get(f"/api/plans/{plan['id']}/report").text,
            self.generate("booking_id\nB1\n").text,
            self.client.post("/api/plans/generate", data={"dive_date": "bad"}, files=upload(GOOD_CSV)).text,
        ]
        for text in responses:
            for fragment in (str(ROOT), self.tmp.name, tempfile.gettempdir(), "/home/", "C:\\"):
                self.assertNotIn(fragment, text)

    def test_should_show_only_the_base_name_of_an_uploaded_file(self):
        plan = self.client.post("/api/plans/generate", data={"dive_date": "2026-11-30"},
                                files=upload(GOOD_CSV, "..\\..\\secret\\my bookings.csv")).json()

        self.assertEqual(plan["source_name"], "my bookings.csv")

    def test_should_never_modify_the_sample_files(self):
        before = digest(SAMPLES)
        self.generate()
        self.client.post("/api/plans/generate", data={"dive_date": "2026-11-30", "source": "sample"})
        self.client.post("/api/bookings/preview", data={"dive_date": "2026-11-30", "source": "sample"})

        self.assertEqual(digest(SAMPLES), before)

    def test_should_write_saved_plans_only_inside_the_configured_data_directory(self):
        self.generate()

        saved = sorted(p.relative_to(self.tmp.name).parts[0] for p in Path(self.tmp.name).rglob("*") if p.is_file())
        self.assertTrue(saved and set(saved) == {"plans"})

    def test_should_answer_cors_preflight_for_the_local_frontend_only(self):
        ok = self.client.options("/api/health", headers={"Origin": "http://localhost:3000",
                                                         "Access-Control-Request-Method": "GET"})
        other = self.client.options("/api/health", headers={"Origin": "http://evil.example",
                                                             "Access-Control-Request-Method": "GET"})

        self.assertEqual(ok.headers.get("access-control-allow-origin"), "http://localhost:3000")
        self.assertIsNone(other.headers.get("access-control-allow-origin"))

    def test_should_expose_the_confirmed_rules_read_only(self):
        body = self.client.get("/api/settings").json()

        self.assertEqual((body["max_batches"], body["target_underwater_minutes"], body["dm_tail_mode"]),
                         (4, 120, "always"))
        self.assertEqual(body["sites"], ["Site A", "Site A", "Site B", "Site B"])
        self.assertEqual(body["unconfirmed"], [])
        self.assertEqual(self.client.post("/api/settings", json={}).status_code, 405)

    def test_should_return_activity_catalogue(self):
        body = self.client.get("/api/activities/catalogue").json()

        self.assertIn("version", body)
        self.assertIn("activities", body)
        self.assertIn("categories", body)
        self.assertGreater(len(body["activities"]), 10)
        self.assertIn("First-Time Divers", body["categories"])
        self.assertIn("Beginner Certification Courses", body["categories"])
        self.assertIn("Fun Dives", body["categories"])
        # Check that each activity has required fields
        for activity in body["activities"]:
            self.assertIn("code", activity)
            self.assertIn("name", activity)
            self.assertIn("category", activity)
            self.assertIn("planner_participation", activity)
            self.assertIn("configuration_status", activity)

    def test_should_generate_plan_from_manual_entries(self):
        manual_entries = [
            {"activityCode": "DSD_40", "guestCount": 2},
            {"activityCode": "FUN_DIVE_1D", "guestCount": 3},
        ]
        import json
        r = self.client.post("/api/plans/generate", data={
            "dive_date": "2026-11-30",
            "source": "manual",
            "manual_entries": json.dumps(manual_entries),
        })
        self.assertEqual(r.status_code, 201)
        plan = r.json()
        self.assertEqual(plan["source"], "manual")
        self.assertEqual(plan["source_name"], "manual entry")
        self.assertEqual(plan["summary"]["total_guests"], 5)
        # Check activities breakdown
        activity_codes = {a["activity_code"] for a in plan["activities"]}
        self.assertIn("DSD_40", activity_codes)
        self.assertIn("FUN_DIVE_1D", activity_codes)

    def test_should_reject_manual_generation_without_entries(self):
        r = self.client.post("/api/plans/generate", data={
            "dive_date": "2026-11-30",
            "source": "manual",
            "manual_entries": "[]",
        })
        self.assertEqual(r.status_code, 400)
        self.assertIn("No manual entries provided", r.json()["detail"]["message"])

    def test_should_reject_manual_generation_with_unknown_activity(self):
        manual_entries = [
            {"activityCode": "UNKNOWN_ACTIVITY", "guestCount": 1},
        ]
        import json
        r = self.client.post("/api/plans/generate", data={
            "dive_date": "2026-11-30",
            "source": "manual",
            "manual_entries": json.dumps(manual_entries),
        })
        self.assertEqual(r.status_code, 422)
        self.assertIn("Unknown activity code", r.json()["detail"]["message"])


if __name__ == "__main__":
    unittest.main()
