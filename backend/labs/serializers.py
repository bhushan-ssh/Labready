from collections import Counter

from rest_framework import serializers

from .models import Computer, Lab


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
