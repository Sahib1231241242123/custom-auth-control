from rest_framework.permissions import BasePermission
from rest_framework.exceptions import NotAuthenticated, PermissionDenied

from core.services import user_has_access


class HasResourceAccess(BasePermission):
    message = "Forbidden."

    def has_permission(self, request, view):
        user = request.user
        if user is None:
            raise NotAuthenticated("Authentication credentials were not provided.")

        resource = getattr(view, "required_resource", None)
        action = getattr(view, "required_action", None)
        if not resource or not action:
            return True

        if user_has_access(user, resource, action):
            return True

        raise PermissionDenied("Forbidden.")
