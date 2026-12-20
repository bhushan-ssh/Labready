import uuid
from datetime import timedelta

from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from labs.models import Computer, Lab, Practical

from .models import Issue

PASSWORD = "only-for-automated-tests"


class ApiTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user("student", password=PASSWORD)
        cls.other = User.objects.create_user("student2", password=PASSWORD)
        cls.assistant = User.objects.create_user(
            "assistant", password=PASSWORD, role=User.Role.ASSISTANT
        )
        cls.lab = Lab.objects.create(name="Lab 1")
        cls.pc = Computer.objects.create(lab=cls.lab, label="PC-01", row=1, column=1)

    def setUp(self):
        cache.clear()  # Login attempts are counted in the cache.

    def report(self, user, category="no_power", **extra):
        self.client.force_authenticate(user)
        return self.client.post(
            "/api/issues/",
            {"computer": self.pc.qr_token, "category": category, **extra},
            format="json",
        )

    def move(self, user, issue_id, new_status, **extra):
        self.client.force_authenticate(user)
        return self.client.post(
            f"/api/issues/{issue_id}/status/", {"status": new_status, **extra}, format="json"
        )


class LoginTests(ApiTestCase):
    def login(self, client, password=PASSWORD, username="student", **headers):
        return client.post(
            "/api/auth/login/",
            {"username": username, "password": password},
            format="json",
            **headers,
        )

    def test_login_me_logout(self):
        self.assertEqual(self.login(self.client).status_code, 200)
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.data["role"], "student")
        self.assertNotIn("password", me.data)
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 403)

    def test_wrong_password(self):
        self.assertEqual(self.login(self.client, "wrong").status_code, 400)

    def test_login_requires_csrf_token(self):
        client = APIClient(enforce_csrf_checks=True)
        self.assertEqual(self.login(client).status_code, 403)
        client.get("/api/auth/csrf/")
        token = client.cookies["csrftoken"].value
        self.assertEqual(self.login(client, HTTP_X_CSRFTOKEN=token).status_code, 200)

    def test_repeated_failures_block_only_that_username(self):
        for _ in range(10):
            self.login(self.client, "wrong")
        self.assertEqual(self.login(self.client).status_code, 429)
        self.assertEqual(self.login(self.client, username="student2").status_code, 200)

    def test_everything_else_needs_login(self):
        for url in [
            "/api/auth/me/",
            "/api/staff/",
            "/api/labs/",
            f"/api/labs/{self.lab.pk}/",
            f"/api/computers/{self.pc.qr_token}/",
            "/api/issues/",
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)


class LabTests(ApiTestCase):
    def test_map_and_counts_follow_issues(self):
        self.report(self.student)
        lab = self.client.get(f"/api/labs/{self.lab.pk}/").data
        self.assertEqual(lab["computers"][0]["condition"], "unusable")
        self.assertEqual(lab["counts"], {"working": 0, "partial": 0, "unusable": 1})

    def test_map_queries_do_not_grow_with_pcs(self):
        for n in range(2, 32):
            Computer.objects.create(lab=self.lab, label=f"PC-{n:02}", row=n, column=1)
        self.client.force_authenticate(self.student)
        with self.assertNumQueries(3):  # lab, PCs, open issues
            self.client.get(f"/api/labs/{self.lab.pk}/")

    def test_pc_page_separates_open_and_past_issues(self):
        issue_id = self.report(self.student).data["id"]
        url = f"/api/computers/{self.pc.qr_token}/"
        self.assertEqual(len(self.client.get(url).data["open_issues"]), 1)
        self.move(self.assistant, issue_id, "assigned", assigned_to=self.assistant.pk)
        self.move(self.assistant, issue_id, "in_progress")
        self.move(self.assistant, issue_id, "fixed")
        page = self.client.get(url).data
        self.assertEqual((len(page["open_issues"]), len(page["past_issues"])), (0, 1))
        self.assertEqual(page["condition"], "working")

    def test_qr_codes_are_for_staff_and_open_the_pc_page(self):
        url = f"/api/labs/{self.lab.pk}/qr-codes/"
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_authenticate(self.assistant)
        with self.settings(SITE_URL="https://labs.example.com"):
            code = self.client.get(url).data["codes"][0]
        self.assertEqual(code["url"], f"https://labs.example.com/pc/{self.pc.qr_token}")
        self.assertEqual({len(row) for row in code["modules"]}, {len(code["modules"])})

    def test_unknown_pc(self):
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get(f"/api/computers/{uuid.uuid4()}/").status_code, 404)


class IssueTests(ApiTestCase):
    def test_second_report_becomes_i_have_this_too(self):
        first = self.report(self.student)
        second = self.report(self.other)
        self.assertEqual((first.status_code, second.status_code), (201, 200))
        self.assertEqual(second.data["id"], first.data["id"])
        self.assertEqual(second.data["also_affected"], 1)

    def test_bad_reports_are_rejected(self):
        self.assertEqual(self.report(self.student, "nonsense").status_code, 400)
        self.assertEqual(self.report(self.student, "other").status_code, 400)
        self.assertEqual(
            self.report(self.student, "other", description="Broken chair").status_code, 201
        )

    def test_repair_flow(self):
        issue_id = self.report(self.student).data["id"]
        steps = [
            (self.assistant, "assigned", {"assigned_to": self.assistant.pk}),
            (self.assistant, "in_progress", {}),
            (self.assistant, "fixed", {"note": "Replaced power cable"}),
            (self.student, "confirmed", {}),
        ]
        for user, new_status, extra in steps:
            response = self.move(user, issue_id, new_status, **extra)
            self.assertEqual(response.status_code, 200, response.data)
            self.assertEqual(response.data["status"], new_status)
        self.assertEqual(len(response.data["updates"]), 5)

    def test_student_cannot_do_staff_actions(self):
        issue_id = self.report(self.student).data["id"]
        response = self.move(
            self.student, issue_id, "assigned", assigned_to=self.assistant.pk
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get("/api/staff/").status_code, 403)
        self.assertEqual(Issue.objects.get(pk=issue_id).status, "reported")

    def test_skipping_steps_gives_a_clear_error(self):
        issue_id = self.report(self.student).data["id"]
        response = self.move(self.assistant, issue_id, "fixed")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Cannot move", response.data["detail"])

    def test_names_are_hidden_from_students(self):
        issue_id = self.report(self.student).data["id"]
        url = f"/api/issues/{issue_id}/"
        self.client.force_authenticate(self.other)
        seen = self.client.get(url).data
        self.assertNotIn("reported_by", seen)
        self.assertNotIn("assigned_to", seen)
        self.assertNotIn("changed_by", seen["updates"][0])
        self.client.force_authenticate(self.assistant)
        self.assertEqual(self.client.get(url).data["reported_by"], "student")

    def test_issue_list_by_role_and_filter(self):
        self.report(self.student)

        def count(user, query=""):
            self.client.force_authenticate(user)
            return self.client.get(f"/api/issues/{query}").data["count"]

        self.assertEqual(count(self.student), 1)
        self.assertEqual(count(self.other), 0)
        self.assertEqual(count(self.assistant), 1)
        self.assertEqual(count(self.assistant, "?status=fixed"), 0)
        self.assertEqual(count(self.assistant, f"?lab={self.lab.pk}&category=no_power"), 1)
        self.report(self.other)
        self.assertEqual(count(self.other), 1)
        self.assertEqual(self.client.get("/api/issues/?lab=abc").status_code, 400)

    def test_open_and_mine_filters(self):
        issue_id = self.report(self.student).data["id"]

        def count(query):
            self.client.force_authenticate(self.assistant)
            return self.client.get(f"/api/issues/{query}").data["count"]

        self.assertEqual((count("?status=open"), count("?mine=true")), (1, 0))
        self.move(self.assistant, issue_id, "assigned", assigned_to=self.assistant.pk)
        self.assertEqual((count("?status=open"), count("?mine=true")), (1, 1))
        self.move(self.assistant, issue_id, "in_progress")
        self.move(self.assistant, issue_id, "fixed")
        self.assertEqual((count("?status=open"), count("?status=fixed")), (0, 1))


class PracticalTests(ApiTestCase):
    def create(self, user, **changes):
        self.client.force_authenticate(user)
        data = {
            "title": "Python practical",
            "lab": self.lab.pk,
            "starts_at": (timezone.now() + timedelta(days=1)).isoformat(),
            "students": 30,
            **changes,
        }
        return self.client.post("/api/practicals/", data, format="json")

    def test_readiness_counts_working_pcs_and_lists_the_rest(self):
        Computer.objects.create(lab=self.lab, label="PC-02", row=1, column=2)
        self.report(self.student)
        self.assertEqual(self.create(self.assistant).status_code, 201)
        self.client.force_authenticate(self.student)
        practical = self.client.get("/api/practicals/").data[0]
        self.assertEqual(practical["working"], 1)
        self.assertEqual([c["label"] for c in practical["to_fix"]], ["PC-01"])

    def test_only_staff_can_add_or_remove(self):
        self.assertEqual(self.create(self.student).status_code, 403)
        url = f"/api/practicals/{self.create(self.assistant).data['id']}/"
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_authenticate(self.assistant)
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_bad_practicals_are_rejected(self):
        past = (timezone.now() - timedelta(hours=1)).isoformat()
        for changes in [{"starts_at": past}, {"students": 0}, {"lab": 9999}, {"title": ""}]:
            with self.subTest(changes=changes):
                self.assertEqual(self.create(self.assistant, **changes).status_code, 400)

    def test_open_issues_needed_soonest_come_first(self):
        now = timezone.now()
        pcs = {}
        for name in ["Later", "Soon", "None"]:
            lab = Lab.objects.create(name=name)
            pcs[name] = Computer.objects.create(lab=lab, label="PC-01", row=1, column=1)
        for name, days in [("Later", 5), ("Soon", 1), ("Soon", 9), ("None", -1)]:
            Practical.objects.create(
                lab=pcs[name].lab, title=name, starts_at=now + timedelta(days=days), students=10
            )
        self.client.force_authenticate(self.assistant)
        for pc in pcs.values():
            self.client.post(
                "/api/issues/", {"computer": pc.qr_token, "category": "no_os"}, format="json"
            )
        issues = self.client.get("/api/issues/?status=open").data["results"]
        self.assertEqual([i["computer"]["lab"] for i in issues], ["Soon", "Later", "None"])
        self.assertIsNone(issues[2]["needed_at"])


class StatsTests(ApiTestCase):
    def stats(self, query=""):
        self.client.force_authenticate(self.assistant)
        return self.client.get(f"/api/stats/{query}")

    def test_empty_dashboard(self):
        data = self.stats().data
        self.assertEqual((data["total_pcs"], data["open_problems"]), (1, 0))
        self.assertIsNone(data["average_repair_hours"])
        self.assertEqual((data["by_category"], data["worst_pcs"]), ([], []))

    def test_numbers(self):
        second = Computer.objects.create(lab=self.lab, label="PC-02", row=1, column=2)
        now = timezone.now()

        def issue(pc, category, created_days_ago, **extra):
            made = Issue.objects.create(
                computer=pc, category=category, reported_by=self.student, **extra
            )
            Issue.objects.filter(pk=made.pk).update(created_at=now - timedelta(days=created_days_ago))

        issue(self.pc, "no_power", 1)
        issue(self.pc, "no_os", 1)
        issue(self.pc, "no_internet", 1)
        issue(second, "no_internet", 1, status="fixed", fixed_at=now - timedelta(hours=14))
        issue(second, "no_os", 3, status="confirmed", fixed_at=now - timedelta(hours=42))
        issue(second, "other", 60, status="confirmed", fixed_at=now - timedelta(days=50))

        data = self.stats().data
        self.assertEqual(data["open_problems"], 3)
        self.assertEqual(data["unusable_pcs"], 1)
        self.assertEqual(data["waiting_for_check"], 1)
        self.assertEqual(data["average_repair_hours"], 20.0)  # 10 and 30 hours
        self.assertEqual(
            [(c["category"], c["count"]) for c in data["by_category"]],
            [("no_internet", 2), ("no_os", 2), ("no_power", 1)],
        )
        self.assertEqual([(p["label"], p["count"]) for p in data["worst_pcs"]], [("PC-01", 3), ("PC-02", 2)])
        self.assertEqual(self.stats("?days=90").data["worst_pcs"][0]["count"], 3)

    def test_staff_only_and_fixed_periods(self):
        self.assertEqual(self.stats("?days=5").status_code, 400)
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get("/api/stats/").status_code, 403)
