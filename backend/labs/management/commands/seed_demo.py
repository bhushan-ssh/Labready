from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from issues.models import Issue
from issues.services import report_issue
from labs.models import Computer, Lab

# Public on purpose: these accounts are only for trying the app locally.
DEMO_PASSWORD = "labready-demo"
DEMO_USERS = {
    "demo_student": User.Role.STUDENT,
    "demo_assistant": User.Role.ASSISTANT,
}
# name: (location, rows, columns, {PC number: problem})
C = Issue.Category
DEMO_LABS = {
    "Demo Lab 1": (
        "First floor",
        5,
        6,
        {3: C.NO_POWER, 8: C.NO_INTERNET, 14: C.NO_OS, 21: C.LOGIN_FAILED, 27: C.MISSING_SOFTWARE},
    ),
    "Demo Lab 2": ("Second floor", 4, 5, {6: C.NO_INTERNET, 17: C.NO_POWER}),
}


class Command(BaseCommand):
    help = "Add sample labs, PCs, issues and accounts for local development."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo accounts have a public password. Use DEBUG mode only.")

        users = {}
        for username, role in DEMO_USERS.items():
            user, created = User.objects.get_or_create(username=username, defaults={"role": role})
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
            users[username] = user

        for name, (location, rows, columns, problems) in DEMO_LABS.items():
            lab, created = Lab.objects.get_or_create(name=name, defaults={"location": location})
            if not created:
                self.stdout.write(f"{name} already exists, skipped.")
                continue
            for number in range(1, rows * columns + 1):
                row, column = divmod(number - 1, columns)
                computer = Computer.objects.create(
                    lab=lab, label=f"PC-{number:02}", row=row + 1, column=column + 1
                )
                if number in problems:
                    report_issue(
                        computer=computer,
                        category=problems[number],
                        user=users["demo_student"],
                    )
        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
