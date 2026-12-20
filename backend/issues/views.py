import uuid

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import F
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsLabStaff
from accounts.throttles import VisitorThrottle

from .models import OPEN_STATUSES, Issue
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


def visitor_id(request):
    """A random id kept in this browser's session. It says nothing about the person."""
    return request.session.setdefault("visitor", uuid.uuid4().hex)


def issue_data(issue, request):
    issue = Issue.objects.for_display().get(pk=issue.pk)
    return IssueDetailSerializer(issue, context={"request": request}).data


class IssueListView(generics.ListAPIView):
    """Staff list issues to repair. Everyone else reports them from a PC's QR code."""

    serializer_class = IssueSerializer
    throttle_classes = [VisitorThrottle]

    def get_permissions(self):
        return [AllowAny() if self.request.method == "POST" else IsLabStaff()]

    def get_queryset(self):
        filters = IssueFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        issues = Issue.objects.for_display()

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
            issues = issues.filter(assigned_to=self.request.user)
        return issues

    def post(self, request):
        """201 for a new issue, 200 when it was already open on this PC."""
        if request.user.is_authenticated and request.user.is_lab_staff:
            raise PermissionDenied("Lab staff repair problems. Log out to report one.")
        serializer = ReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if request.user.is_authenticated:
            reporter = {"user": request.user}
        else:
            reporter = {"visitor": visitor_id(request)}
        try:
            issue, created = report_issue(**reporter, **serializer.validated_data)
        except DjangoValidationError as error:
            raise ValidationError({"detail": error.messages[0]}) from error
        return Response(
            issue_data(issue, request),
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class IssueDetailView(generics.RetrieveAPIView):
    permission_classes = [IsLabStaff]
    serializer_class = IssueDetailSerializer

    def get_queryset(self):
        return Issue.objects.for_display()


class IssueStatusView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [VisitorThrottle]

    def post(self, request, pk):
        issue = get_object_or_404(Issue.objects.select_related("computer"), pk=pk)
        serializer = StatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = request.user if request.user.is_authenticated else None
        is_staff = bool(user and user.is_lab_staff)
        if not is_staff and data["computer"] != issue.computer.qr_token:
            raise PermissionDenied("Scan the QR code on this PC first.")
        try:
            issue = change_status(
                issue=issue,
                new_status=data["status"],
                user=user,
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
