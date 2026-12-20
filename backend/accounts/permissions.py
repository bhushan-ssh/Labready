from rest_framework.permissions import BasePermission


class IsLabStaff(BasePermission):
    message = "Only lab staff can do this."

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_lab_staff
