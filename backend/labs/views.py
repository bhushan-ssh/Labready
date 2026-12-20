from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from issues.models import OPEN_STATUSES, Issue
from issues.serializers import IssueDetailSerializer

from .models import Computer, Lab
from .serializers import ComputerSerializer, LabMapSerializer, LabSerializer

PAST_ISSUES_SHOWN = 20


def labs_with_open_issues():
    """Load PCs and their open issues up front, not with one query per PC."""
    return Lab.objects.prefetch_related(
        "computers",
        Prefetch("computers__issues", queryset=Issue.objects.filter(status__in=OPEN_STATUSES)),
    )


class LabListView(generics.ListAPIView):
    serializer_class = LabSerializer
    pagination_class = None

    def get_queryset(self):
        return labs_with_open_issues()


class LabMapView(generics.RetrieveAPIView):
    serializer_class = LabMapSerializer

    def get_queryset(self):
        return labs_with_open_issues()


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
