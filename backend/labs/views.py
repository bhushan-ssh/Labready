import qrcode
from django.conf import settings
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import SAFE_METHODS
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsLabStaff
from issues.models import OPEN_STATUSES, Issue
from issues.serializers import IssueDetailSerializer

from .models import Computer, Lab, Practical
from .serializers import (
    ComputerSerializer,
    LabMapSerializer,
    LabSerializer,
    PracticalSerializer,
)

PAST_ISSUES_SHOWN = 20


def qr_modules(text):
    """Return the QR code as rows of 1s and 0s, which React draws as an SVG."""
    code = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    code.add_data(text)
    code.make(fit=True)
    return ["".join("1" if dark else "0" for dark in row) for row in code.get_matrix()]


def open_issues(path):
    return Prefetch(
        f"{path}__issues", queryset=Issue.objects.filter(status__in=OPEN_STATUSES)
    )


def labs_with_open_issues():
    """Load PCs and their open issues up front, not with one query per PC."""
    return Lab.objects.prefetch_related("computers", open_issues("computers"))


class LabListView(generics.ListAPIView):
    serializer_class = LabSerializer
    pagination_class = None

    def get_queryset(self):
        return labs_with_open_issues()


class LabMapView(generics.RetrieveAPIView):
    serializer_class = LabMapSerializer

    def get_queryset(self):
        return labs_with_open_issues()


class StaffCanChangeMixin:
    """Everyone logged in can read. Only lab staff can make changes."""

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return super().get_permissions()
        return [IsLabStaff()]


class PracticalListView(StaffCanChangeMixin, generics.ListCreateAPIView):
    """Upcoming practicals, each with how ready its lab is right now."""

    serializer_class = PracticalSerializer
    pagination_class = None

    def get_queryset(self):
        return (
            Practical.objects.upcoming()
            .select_related("lab")
            .prefetch_related("lab__computers", open_issues("lab__computers"))
        )


class PracticalView(StaffCanChangeMixin, generics.DestroyAPIView):
    queryset = Practical.objects.all()


class LabQrCodesView(APIView):
    """One code per PC, for staff to print and stick on the machines."""

    permission_classes = [IsLabStaff]

    def get(self, request, pk):
        lab = get_object_or_404(Lab.objects.prefetch_related("computers"), pk=pk)
        site = settings.SITE_URL or f"{request.scheme}://{request.get_host()}"
        codes = []
        for computer in lab.computers.all():
            url = f"{site}/pc/{computer.qr_token}"
            codes.append({"label": computer.label, "url": url, "modules": qr_modules(url)})
        return Response({"id": lab.pk, "name": lab.name, "site": site, "codes": codes})


class ComputerView(APIView):
    """The page opened by scanning a PC's QR code."""

    def get(self, request, qr_token):
        computer = get_object_or_404(Computer.objects.select_related("lab"), qr_token=qr_token)
        issues = Issue.objects.for_display().filter(computer=computer)
        context = {"request": request}

        def serialize(queryset):
            return IssueDetailSerializer(queryset, many=True, context=context).data

        return Response(
            {
                **ComputerSerializer(computer).data,
                "lab": {"id": computer.lab_id, "name": computer.lab.name},
                "open_issues": serialize(issues.filter(status__in=OPEN_STATUSES)),
                "past_issues": serialize(
                    issues.exclude(status__in=OPEN_STATUSES)[:PAST_ISSUES_SHOWN]
                ),
            }
        )
