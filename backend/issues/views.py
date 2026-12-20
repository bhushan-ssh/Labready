from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Exists, F, OuterRef, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsLabStaff

from .models import OPEN_STATUSES, Issue, IssueConfirmation
from .serializers import (
    IssueDetailSerializer,
    IssueFilterSerializer,
    IssueSerializer,
    ReportSerializer,
    StatsFilterSerializer,
    StatusChangeSerializer,
)
from .services import change_status, report_issue
from .stats import dashboard_stats


def issue_data(issue, request):
    issue = Issue.objects.for_display().get(pk=issue.pk)
    return IssueDetailSerializer(issue, context={"request": request}).data


class IssueListView(generics.ListAPIView):
    """Staff see every issue. Students see those they reported or also have."""

    serializer_class = IssueSerializer

    def get_queryset(self):
        filters = IssueFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        issues = Issue.objects.for_display()

        user = self.request.user
        if not user.is_lab_staff:
            # Exists avoids a join that would change the also_affected count.
            confirmed = IssueConfirmation.objects.filter(issue=OuterRef("pk"), user=user)
            issues = issues.filter(Q(reported_by=user) | Exists(confirmed))

        wanted = filters.validated_data
        if wanted.get("status") == "open":
            # Labs with the next practical come first.
            issues = issues.filter(status__in=OPEN_STATUSES).order_by(
                F("needed_at").asc(nulls_last=True), "-created_at", "-id"
            )
        elif "status" in wanted:
            issues = issues.filter(status=wanted["status"])
        if "category" in wanted:
            issues = issues.filter(category=wanted["category"])
        if "lab" in wanted:
            issues = issues.filter(computer__lab_id=wanted["lab"])
        if wanted["mine"]:
            issues = issues.filter(assigned_to=user)
        return issues

    def post(self, request):
        """201 for a new issue, 200 when it was already open on this PC."""
        serializer = ReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        issue, created = report_issue(user=request.user, **serializer.validated_data)
        return Response(
            issue_data(issue, request),
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class IssueDetailView(generics.RetrieveAPIView):
    serializer_class = IssueDetailSerializer

    def get_queryset(self):
        return Issue.objects.for_display()


class IssueStatusView(APIView):
    def post(self, request, pk):
        issue = get_object_or_404(Issue, pk=pk)
        serializer = StatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            issue = change_status(
                issue=issue,
                new_status=data["status"],
                user=request.user,
                note=data["note"],
                assigned_to=data["assigned_to"],
            )
        except DjangoValidationError as error:
            raise ValidationError({"detail": error.messages[0]}) from error
        return Response(issue_data(issue, request))


class StatsView(APIView):
    permission_classes = [IsLabStaff]

    def get(self, request):
        filters = StatsFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        return Response(dashboard_stats(filters.validated_data["days"]))
