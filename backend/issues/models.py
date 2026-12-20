from django.conf import settings
from django.db import models

from labs.models import Computer, Practical


class IssueQuerySet(models.QuerySet):
    def for_display(self):
        """Load everything the API shows about an issue in a fixed number of queries."""
        next_practical = Practical.objects.upcoming().filter(
            lab=models.OuterRef("computer__lab")
        )
        return (
            self.select_related("computer__lab", "reported_by", "assigned_to")
            .prefetch_related("updates__changed_by")
            .annotate(
                also_affected=models.Count("confirmations"),
                needed_at=models.Subquery(next_practical.values("starts_at")[:1]),
            )
            .order_by("-created_at", "-id")
        )


class Issue(models.Model):
    class Category(models.TextChoices):
        NO_POWER = "no_power", "Won't turn on"
        NO_OS = "no_os", "Operating system missing"
        NO_INTERNET = "no_internet", "No internet"
        LOGIN_FAILED = "login_failed", "Password not working"
        MISSING_SOFTWARE = "missing_software", "Software missing"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        REPORTED = "reported", "Reported"
        ASSIGNED = "assigned", "Assigned"
        IN_PROGRESS = "in_progress", "In progress"
        FIXED = "fixed", "Fixed"
        CONFIRMED = "confirmed", "Confirmed"

    computer = models.ForeignKey(Computer, on_delete=models.PROTECT, related_name="issues")
    category = models.CharField(max_length=30, choices=Category.choices)
    description = models.TextField(blank=True, help_text="Never write passwords here.")
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.REPORTED, editable=False
    )
    # Empty when someone reported by scanning the QR code.
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reported_issues",
    )
    # Identifies the account or browser, so nobody counts twice for one problem.
    reporter_key = models.CharField(max_length=60, editable=False)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_issues",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    fixed_at = models.DateTimeField(null=True, blank=True, editable=False)
    # Filled only while the issue is open, so the database itself blocks duplicates.
    # MySQL has no conditional unique constraints, but allows many NULLs here.
    open_key = models.CharField(max_length=80, null=True, unique=True, editable=False)

    objects = IssueQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.computer}: {self.get_category_display()}"

    def save(self, *args, **kwargs):
        is_open = self.status in OPEN_STATUSES
        if is_open and self.category != self.Category.OTHER:
            self.open_key = f"{self.computer_id}:{self.category}"
        else:
            self.open_key = None
        super().save(*args, **kwargs)


OPEN_STATUSES = frozenset(
    {Issue.Status.REPORTED, Issue.Status.ASSIGNED, Issue.Status.IN_PROGRESS}
)
BLOCKING_CATEGORIES = frozenset(
    {Issue.Category.NO_POWER, Issue.Category.NO_OS, Issue.Category.LOGIN_FAILED}
)


class IssueConfirmation(models.Model):
    """Someone else saying "I have this too"."""

    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name="confirmations")
    reporter_key = models.CharField(max_length=60, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["issue", "reporter_key"], name="one_confirmation_per_reporter"
            )
        ]


class IssueUpdate(models.Model):
    """One entry in an issue's status history."""

    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name="updates")
    old_status = models.CharField(max_length=20, choices=Issue.Status.choices, blank=True)
    new_status = models.CharField(max_length=20, choices=Issue.Status.choices)
    # Empty when a visitor reported, confirmed or reopened the issue.
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True
    )
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
