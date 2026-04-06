from django.utils import timezone

from core.models import AccessRule, UserSession


def revoke_all_user_sessions(user_id: int) -> int:
    return UserSession.objects.filter(
        user_id=user_id,
        revoked_at__isnull=True,
    ).update(revoked_at=timezone.now())


def user_has_access(user, resource_code: str, action_code: str) -> bool:
    if not user or not user.is_active:
        return False

    role_codes = list(user.role_codes)
    if "admin" in role_codes:
        return True

    return AccessRule.objects.filter(
        role__code__in=role_codes,
        resource__code=resource_code,
        action__code=action_code,
        is_allowed=True,
    ).exists()


def get_user_effective_rules(user) -> list[dict]:
    role_codes = list(user.role_codes)
    rows = AccessRule.objects.select_related("role", "resource", "action").filter(
        role__code__in=role_codes,
        is_allowed=True,
    )
    return [
        {
            "role": row.role.code,
            "resource": row.resource.code,
            "action": row.action.code,
        }
        for row in rows
    ]
