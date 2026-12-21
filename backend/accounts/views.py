from django.contrib.auth import authenticate, login, logout
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .permissions import IsLabStaff
from .serializers import (
    CurrentUserSerializer,
    LoginSerializer,
    StaffSerializer,
)
from .throttles import LoginThrottle


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    """React calls this first to receive the CSRF cookie needed for POST requests."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)


# REST Framework only checks CSRF for logged-in users, so login adds it here.
@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request, **serializer.validated_data)
        if user is None:
            raise ValidationError({"detail": "Incorrect username or password."})
        if not user.is_lab_staff:
            raise ValidationError({"detail": "This account does not have a lab staff role."})
        login(request, user)
        return Response(CurrentUserSerializer(user).data)


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CurrentUserView(APIView):
    """Open to everyone, so React can ask whether anyone is logged in."""

    permission_classes = [AllowAny]

    def get(self, request):
        user = request.user
        data = CurrentUserSerializer(user).data if user.is_authenticated else None
        return Response({"user": data})


class StaffListView(generics.ListAPIView):
    """People an issue can be assigned to."""

    permission_classes = [IsLabStaff]
    serializer_class = StaffSerializer
    pagination_class = None
    queryset = User.objects.filter(
        Q(role__in=[User.Role.ASSISTANT, User.Role.ADMIN]) | Q(is_superuser=True),
        is_active=True,
    ).order_by("username")
