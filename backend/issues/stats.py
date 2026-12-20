"""Numbers for the staff dashboard."""

from datetime import timedelta

from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F
from django.utils import timezone

from labs.models import Computer

from .models import BLOCKING_CATEGORIES, OPEN_STATUSES, Issue

WORST_PCS_SHOWN = 5


def dashboard_stats(days):
    since = timezone.now() - timedelta(days=days)
    recent = Issue.objects.filter(created_at__gte=since)
    open_issues = Issue.objects.filter(status__in=OPEN_STATUSES)

    repair_time = ExpressionWrapper(F("fixed_at") - F("created_at"), output_field=DurationField())
    average = Issue.objects.filter(fixed_at__gte=since).aggregate(value=Avg(repair_time))["value"]

    worst = (
        Computer.objects.filter(issues__created_at__gte=since)
        .annotate(problems=Count("issues"))
        .select_related("lab")
        .order_by("-problems", "lab__name", "label")[:WORST_PCS_SHOWN]
    )
    return {
        "days": days,
        "total_pcs": Computer.objects.count(),
        "unusable_pcs": open_issues.filter(category__in=BLOCKING_CATEGORIES)
        .values("computer")
        .distinct()
        .count(),
        "open_problems": open_issues.count(),
        "waiting_for_check": Issue.objects.filter(status=Issue.Status.FIXED).count(),
        "average_repair_hours": (
            None if average is None else round(average.total_seconds() / 3600, 1)
        ),
        "by_category": list(
            recent.order_by()
            .values("category")
            .annotate(count=Count("id"))
            .order_by("-count", "category")
        ),
        "worst_pcs": [
            {
                "qr_token": str(pc.qr_token),
                "label": pc.label,
                "lab": pc.lab.name,
                "count": pc.problems,
            }
            for pc in worst
        ],
    }
