import uuid

from django.db import models


class Lab(models.Model):
    name = models.CharField(max_length=100, unique=True)
    location = models.CharField(max_length=150, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Computer(models.Model):
    class Condition(models.TextChoices):
        WORKING = "working", "Working"
        PARTIAL = "partial", "Partly working"
        UNUSABLE = "unusable", "Unusable"

    lab = models.ForeignKey(Lab, on_delete=models.PROTECT, related_name="computers")
    label = models.CharField(max_length=30, help_text="Label on the PC, e.g. PC-07")
    row = models.PositiveSmallIntegerField()
    column = models.PositiveSmallIntegerField()
    # Used in the QR code link, so PC links cannot be guessed by counting.
    qr_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    class Meta:
        ordering = ["lab", "row", "column"]
        constraints = [
            models.UniqueConstraint(fields=["lab", "label"], name="unique_label_per_lab"),
            models.UniqueConstraint(fields=["lab", "row", "column"], name="unique_seat_per_lab"),
        ]

    def __str__(self):
        return f"{self.lab} / {self.label}"

    @property
    def condition(self):
        """Worked out from open issues, so it can never disagree with them."""
        from issues.models import BLOCKING_CATEGORIES, OPEN_STATUSES

        # Filtering in Python lets a lab map use prefetch_related("issues").
        open_categories = {i.category for i in self.issues.all() if i.status in OPEN_STATUSES}
        if open_categories & BLOCKING_CATEGORIES:
            return self.Condition.UNUSABLE
        return self.Condition.PARTIAL if open_categories else self.Condition.WORKING
