from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.models import User
from labs.models import Computer, Lab

from .models import Issue
from .services import change_status, report_issue

C, S = Issue.Category, Issue.Status


class IssueFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user("student")
        cls.other_student = User.objects.create_user("student2")
        cls.assistant = User.objects.create_user("assistant", role=User.Role.ASSISTANT)
        cls.pc = Computer.objects.create(
            lab=Lab.objects.create(name="Lab 1"), label="PC-01", row=1, column=1
        )

    def report(self, category=C.NO_POWER, user=None):
        return report_issue(computer=self.pc, category=category, user=user or self.student)

    def fix(self, issue):
        issue = change_status(
            issue=issue, new_status=S.ASSIGNED, user=self.assistant, assigned_to=self.assistant
        )
        issue = change_status(issue=issue, new_status=S.IN_PROGRESS, user=self.assistant)
        return change_status(issue=issue, new_status=S.FIXED, user=self.assistant)

    def condition(self):
        return Computer.objects.get(pk=self.pc.pk).condition

    def test_condition_follows_open_issues(self):
        self.assertEqual(self.condition(), "working")
        self.report(C.NO_INTERNET)
        self.assertEqual(self.condition(), "partial")
        issue, _ = self.report(C.NO_POWER)
        self.assertEqual(self.condition(), "unusable")
        self.fix(issue)
        self.assertEqual(self.condition(), "partial")

    def test_repeat_report_is_counted_once_per_student(self):
        first, created = self.report()
        self.assertTrue(created)
        for user in (self.student, self.other_student, self.other_student):
            again, created = self.report(user=user)
            self.assertFalse(created)
            self.assertEqual(again, first)
        self.assertEqual(first.confirmations.count(), 1)

    def test_database_blocks_duplicate_open_issue(self):
        self.report()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Issue.objects.create(
                computer=self.pc, category=C.NO_POWER, reported_by=self.student
            )

    def test_other_problems_are_not_merged(self):
        self.assertNotEqual(self.report(C.OTHER)[0], self.report(C.OTHER)[0])

    def test_invalid_category_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.report("nonsense")

    def test_full_repair_is_recorded(self):
        issue = self.fix(self.report()[0])
        self.assertIsNotNone(issue.fixed_at)
        issue = change_status(issue=issue, new_status=S.CONFIRMED, user=self.student)
        self.assertEqual(
            list(issue.updates.values_list("new_status", flat=True)),
            [S.REPORTED, S.ASSIGNED, S.IN_PROGRESS, S.FIXED, S.CONFIRMED],
        )

    def test_steps_cannot_be_skipped(self):
        with self.assertRaises(ValidationError):
            change_status(issue=self.report()[0], new_status=S.FIXED, user=self.assistant)

    def test_student_cannot_do_staff_work(self):
        with self.assertRaises(PermissionDenied):
            change_status(
                issue=self.report()[0],
                new_status=S.ASSIGNED,
                user=self.student,
                assigned_to=self.assistant,
            )

    def test_cannot_assign_to_student(self):
        with self.assertRaises(ValidationError):
            change_status(
                issue=self.report()[0],
                new_status=S.ASSIGNED,
                user=self.assistant,
                assigned_to=self.student,
            )

    def test_reopening(self):
        issue = change_status(
            issue=self.fix(self.report()[0]), new_status=S.REPORTED, user=self.student
        )
        self.assertIsNone(issue.fixed_at)
        self.assertIsNone(issue.assigned_to)
        self.assertEqual(self.condition(), "unusable")

    def test_cannot_reopen_when_same_problem_is_already_open(self):
        old = self.fix(self.report()[0])
        self.report()
        with self.assertRaises(ValidationError):
            change_status(issue=old, new_status=S.REPORTED, user=self.student)
