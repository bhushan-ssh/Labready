from django.contrib.auth import authenticate, login, logout
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from .models import User
from .permissions import IsLabStaff
from .serializers import CurrentUserSerializer, LoginSerializer, StaffSerializer


class LoginThrottle(SimpleRateThrottle):
    """Limit attempts per username and address.

    A whole lab can share one internet address, so limiting by address alone
    would lock out a class logging in together.
    """

    scope = "login"

    def get_cache_key(self, request, view):
        data = request.data if isinstance(request.data, dict) else {}
        username = str(data.get("username", "")).strip().lower()[:150]
        ident = f"{self.get_ident(request)}:{username}".encode().hex()
        return self.cache_format % {"scope": self.scope, "ident": ident}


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
        login(request, user)
        return Response(CurrentUserSerializer(user).data)


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CurrentUserView(APIView):
    def get(self, request):
        return Response(CurrentUserSerializer(request.user).data)


class StaffListView(generics.ListAPIView):
    """People an issue can be assigned to."""

    permission_classes = [IsLabStaff]
    serializer_class = StaffSerializer
    pagination_class = None
    queryset = User.objects.filter(
        Q(role__in=[User.Role.ASSISTANT, User.Role.ADMIN]) | Q(is_superuser=True),
        is_active=True,
    ).order_by("username")
