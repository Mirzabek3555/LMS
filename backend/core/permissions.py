"""
Custom DRF permission classes for role-based access control.
"""
from rest_framework.permissions import BasePermission

from apps.accounts.models import UserRole


class IsSuperAdmin(BasePermission):
    """Only Super Admins can access."""
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.role in [UserRole.SUPER_ADMIN]
        )


class IsAdmin(BasePermission):
    """Admins and above can access."""
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.role in [UserRole.SUPER_ADMIN, UserRole.ADMIN]
        )


class IsMentor(BasePermission):
    """Mentors and above can access."""
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.role in [
                UserRole.SUPER_ADMIN, UserRole.ADMIN,
                UserRole.MENTOR, UserRole.ASSISTANT_MENTOR,
            ]
        )


class IsStudent(BasePermission):
    """Only students can access."""
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.role == UserRole.STUDENT
        )


class IsAdminOrMentor(BasePermission):
    """Admin or Mentor roles."""
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.role in [
                UserRole.SUPER_ADMIN, UserRole.ADMIN,
                UserRole.MENTOR, UserRole.ASSISTANT_MENTOR,
            ]
        )


class IsOwnerOrAdmin(BasePermission):
    """Owner of the object or an admin can access."""
    def has_object_permission(self, request, view, obj):
        if request.user.role in [UserRole.SUPER_ADMIN, UserRole.ADMIN]:
            return True
        return obj.user == request.user or getattr(obj, "created_by", None) == request.user


class IsSameCenterMember(BasePermission):
    """User must belong to the same educational center."""
    def has_object_permission(self, request, view, obj):
        user_center = getattr(request.user, "center", None)
        obj_center = getattr(obj, "center", None)
        if not user_center or not obj_center:
            return False
        return user_center == obj_center
