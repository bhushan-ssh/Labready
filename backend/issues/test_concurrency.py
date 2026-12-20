from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import connection
from django.test import TransactionTestCase, skipUnlessDBFeature

from accounts.models import User
from labs.models import Computer, Lab

from .models import Issue
from .services import report_issue


@skipUnlessDBFeature("has_select_for_update")
class SimultaneousReportTests(TransactionTestCase):
    """Needs real row locks, so this is skipped on SQLite."""

    def test_same_problem_reported_at_once_creates_one_issue(self):
        students = [User.objects.create_user(f"student{n}") for n in range(8)]
        pc = Computer.objects.create(
            lab=Lab.objects.create(name="Lab 1"), label="PC-01", row=1, column=1
        )
        start = Barrier(len(students), timeout=10)

        def report(student):
            try:
                start.wait()
                return report_issue(computer=pc, category="no_power", user=student)[1]
            finally:
                connection.close()

        with ThreadPoolExecutor(len(students)) as pool:
            created = list(pool.map(report, students))

        self.assertEqual(created.count(True), 1)
        self.assertEqual(Issue.objects.get().confirmations.count(), len(students) - 1)
