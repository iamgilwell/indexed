"""
API permissions.

``apis`` is the composition root, so it's the one place allowed to import the
``accounts`` role enum alongside other apps' models.
"""

from __future__ import annotations

from rest_framework.permissions import BasePermission

from accounts.enums import AgencyRole


class IsAgencyMember(BasePermission):
    """Authenticated user bound to an agency (or a system admin)."""

    message = "You must belong to an agency to use this endpoint."

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated):
            return False
        return user.role == AgencyRole.SYSTEM_ADMIN or user.agency_id is not None


class IsAgencyAdmin(BasePermission):
    """Restrict writes to agency admins / system admins."""

    message = "Requires agency-admin privileges."

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated):
            return False
        return user.role in {AgencyRole.AGENCY_ADMIN, AgencyRole.SYSTEM_ADMIN}
