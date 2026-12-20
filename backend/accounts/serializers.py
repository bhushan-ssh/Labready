from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import User


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(trim_whitespace=False)


class SignupSerializer(serializers.ModelSerializer):
    """Only these fields are read, so nobody can choose their own role."""

    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False, write_only=True, max_length=128)

    class Meta:
        model = User
        fields = ["username", "email", "password"]

    def validate_email(self, email):
        email = email.lower()
        if email.rpartition("@")[2] not in settings.SIGNUP_EMAIL_DOMAINS:
            allowed = ", ".join(settings.SIGNUP_EMAIL_DOMAINS)
            raise serializers.ValidationError(f"Use your college email ({allowed}).")
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("This email already has an account.")
        return email

    def validate(self, data):
        user = User(username=data["username"], email=data["email"])
        try:
            validate_password(data["password"], user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error
        return data

    def create(self, data):
        return User.objects.create_user(**data)


class CurrentUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "role", "is_lab_staff"]


class StaffSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name"]
