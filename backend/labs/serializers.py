from collections import Counter

from django.utils import timezone
from rest_framework import serializers

from .models import Computer, Lab, Practical


class LabSerializer(serializers.ModelSerializer):
    counts = serializers.SerializerMethodField()
    seats = serializers.SerializerMethodField()

    class Meta:
        model = Lab
        fields = ["id", "name", "location", "counts", "seats"]

    def get_seats(self, lab):
        """Just enough to draw a small map of the lab."""
        return [
            {"row": c.row, "column": c.column, "condition": c.condition}
            for c in lab.computers.all()
        ]

    def get_counts(self, lab):
        found = Counter(computer.condition for computer in lab.computers.all())
        return {condition.value: found[condition] for condition in Computer.Condition}


class ComputerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Computer
        fields = ["qr_token", "label", "row", "column", "condition"]


class LabMapSerializer(LabSerializer):
    computers = serializers.SerializerMethodField()

    class Meta(LabSerializer.Meta):
        fields = ["id", "name", "location", "counts", "computers"]

    def get_computers(self, lab):
        computers = ComputerSerializer(lab.computers.all(), many=True).data
        if not getattr(self.context["request"].user, "is_lab_staff", False):
            # Only staff and people who scan the code at the PC get its link.
            for computer in computers:
                del computer["qr_token"]
        return computers


class PracticalSerializer(serializers.ModelSerializer):
    lab_name = serializers.CharField(source="lab.name", read_only=True)
    working = serializers.SerializerMethodField()
    to_fix = serializers.SerializerMethodField()

    class Meta:
        model = Practical
        fields = ["id", "title", "lab", "lab_name", "starts_at", "students", "working", "to_fix"]

    def validate_starts_at(self, starts_at):
        if starts_at <= timezone.now():
            raise serializers.ValidationError("Choose a time in the future.")
        return starts_at

    def get_working(self, practical):
        return sum(c.condition == c.Condition.WORKING for c in practical.lab.computers.all())

    def get_to_fix(self, practical):
        broken = [c for c in practical.lab.computers.all() if c.condition != c.Condition.WORKING]
        return ComputerSerializer(broken, many=True).data
