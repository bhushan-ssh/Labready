from rest_framework import serializers

from accounts.models import User
from labs.models import Computer

from .models import Issue, IssueUpdate


class StaffOnlyFieldsMixin:
    """Only lab staff see people's names."""

    staff_only_fields = ()

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not getattr(self.context["request"].user, "is_lab_staff", False):
            for field in self.staff_only_fields:
                data.pop(field, None)
        return data


class IssueUpdateSerializer(StaffOnlyFieldsMixin, serializers.ModelSerializer):
    staff_only_fields = ("changed_by",)
    changed_by = serializers.CharField(source="changed_by.username", default=None)

    class Meta:
        model = IssueUpdate
        fields = ["old_status", "new_status", "note", "created_at", "changed_by"]


class IssueSerializer(StaffOnlyFieldsMixin, serializers.ModelSerializer):
    staff_only_fields = ("reported_by", "assigned_to", "needed_at")
    category_label = serializers.CharField(source="get_category_display")
    computer = serializers.SerializerMethodField()
    also_affected = serializers.IntegerField()
    needed_at = serializers.DateTimeField()
    reported_by = serializers.CharField(source="reported_by.username", default=None)
    assigned_to = serializers.CharField(source="assigned_to.username", default=None)

    class Meta:
        model = Issue
        fields = [
            "id",
            "computer",
            "category",
            "category_label",
            "description",
            "status",
            "also_affected",
            "needed_at",
            "created_at",
            "fixed_at",
            "reported_by",
            "assigned_to",
        ]

    def get_computer(self, issue):
        computer = issue.computer
        return {
            "qr_token": str(computer.qr_token),
            "label": computer.label,
            "lab": computer.lab.name,
        }


class IssueDetailSerializer(IssueSerializer):
    updates = IssueUpdateSerializer(many=True)

    class Meta(IssueSerializer.Meta):
        fields = IssueSerializer.Meta.fields + ["updates"]


class ReportSerializer(serializers.Serializer):
    computer = serializers.SlugRelatedField(
        slug_field="qr_token", queryset=Computer.objects.all()
    )
    category = serializers.ChoiceField(choices=Issue.Category.choices)
    description = serializers.CharField(
        max_length=1000, required=False, allow_blank=True, default=""
    )

    def validate(self, data):
        if data["category"] == Issue.Category.OTHER and not data["description"]:
            raise serializers.ValidationError({"description": "Please describe the problem."})
        return data


class StatusChangeSerializer(serializers.Serializer):
    # People who are not staff must send the QR code's token for this PC.
    computer = serializers.UUIDField(required=False, allow_null=True, default=None)
    status = serializers.ChoiceField(choices=Issue.Status.choices)
    note = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")
    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(is_active=True), required=False, default=None
    )


class IssueFilterSerializer(serializers.Serializer):
    # "open" covers every status where the PC still needs work.
    status = serializers.ChoiceField(
        choices=[("open", "Open"), *Issue.Status.choices], required=False
    )
    mine = serializers.BooleanField(required=False, default=False)
    category = serializers.ChoiceField(choices=Issue.Category.choices, required=False)
    lab = serializers.IntegerField(required=False)


class StatsFilterSerializer(serializers.Serializer):
    days = serializers.ChoiceField(choices=[7, 30, 90], default=30)
