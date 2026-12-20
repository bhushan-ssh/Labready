from collections import Counter

from django.utils import timezone
from rest_framework import serializers

from .models import Computer, Lab, Practical


class LabSerializer(serializers.ModelSerializer):
    counts = serializers.SerializerMethodField()

    class Meta:
        model = Lab
        fields = ["id", "name", "location", "counts"]

    def get_counts(self, lab):
        found = Counter(computer.condition for computer in lab.computers.all())
        return {condition.value: found[condition] for condition in Computer.Condition}


class ComputerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Computer
        fields = ["qr_token", "label", "row", "column", "condition"]


class LabMapSerializer(LabSerializer):
    computers = ComputerSerializer(many=True)

    class Meta(LabSerializer.Meta):
        fields = LabSerializer.Meta.fields + ["computers"]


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
