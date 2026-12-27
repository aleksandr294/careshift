from rest_framework import permissions

from user.enums import UserRoleChoices


def has_role(user, *roles):
    """Return True only for an authenticated user whose role is one of ``roles``."""
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    return getattr(user, "role", None) in roles


class HasRole(permissions.BasePermission):
    """Grant access only to authenticated users with one of ``allowed_roles``; deny everyone else."""

    allowed_roles = ()

    def has_permission(self, request, view):
        return has_role(getattr(request, "user", None), *self.allowed_roles)


class IsPatient(HasRole):
    allowed_roles = (UserRoleChoices.PATIENT,)


class IsCaregiver(HasRole):
    allowed_roles = (UserRoleChoices.CAREGIVER,)
