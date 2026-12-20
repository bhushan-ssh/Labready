"""Rules for reporting and repairing. Views should call these, not edit status directly."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from labs.models import Computer

from .models import OPEN_STATUSES, Issue, IssueConfirmation, IssueUpdate

S = Issue.Status
ALLOWED_TRANSITIONS = {
    S.REPORTED: {S.ASSIGNED},
    S.ASSIGNED: {S.IN_PROGRESS},
    S.IN_PROGRESS: {S.FIXED},
    S.FIXED: {S.CONFIRMED, S.REPORTED},
    S.CONFIRMED: {S.REPORTED},
}
# Students may confirm a fix or say the problem came back. The rest is staff work.
STUDENT_TARGETS = {S.CONFIRMED, S.REPORTED}


def _open_duplicate(computer_id, category):
    if category == Issue.Category.OTHER:
        return None
    return Issue.objects.filter(
        computer_id=computer_id, category=category, status__in=OPEN_STATUSES
    ).first()


@transaction.atomic
def report_issue(*, computer, category, user, description=""):
    """Return (issue, created). A repeat report becomes an "I have this too"."""
    # Locking the PC makes two simultaneous reports run one after the other.
    Computer.objects.select_for_update().get(pk=computer.pk)

    existing = _open_duplicate(computer.pk, category)
    if existing:
        if existing.reported_by_id != user.pk:
            IssueConfirmation.objects.get_or_create(issue=existing, user=user)
        return existing, False

    issue = Issue(
        computer=computer, category=category, reported_by=user, description=description
    )
    issue.full_clean()
    issue.save()
    IssueUpdate.objects.create(issue=issue, new_status=issue.status, changed_by=user)
    return issue, True


@transaction.atomic
def change_status(*, issue, new_status, user, note="", assigned_to=None):
    # Same lock order as report_issue: PC first, then issue.
    Computer.objects.select_for_update().get(pk=issue.computer_id)
    issue = Issue.objects.select_for_update().get(pk=issue.pk)

    if new_status not in ALLOWED_TRANSITIONS[issue.status]:
        raise ValidationError(f"Cannot move an issue from {issue.status} to {new_status}.")
    if not user.is_lab_staff and new_status not in STUDENT_TARGETS:
        raise PermissionDenied("Only lab staff can do this.")

    if new_status == S.ASSIGNED:
        if assigned_to is None or not assigned_to.is_lab_staff:
            raise ValidationError("Assign the issue to a lab staff member.")
        issue.assigned_to = assigned_to
    elif new_status == S.FIXED:
        issue.fixed_at = timezone.now()
    elif new_status == S.REPORTED:
        if _open_duplicate(issue.computer_id, issue.category):
            raise ValidationError("This problem is already open on this PC.")
        issue.assigned_to = None
        issue.fixed_at = None

    old_status, issue.status = issue.status, new_status
    issue.save()
    IssueUpdate.objects.create(
        issue=issue, old_status=old_status, new_status=new_status, changed_by=user, note=note
    )
    return issue
