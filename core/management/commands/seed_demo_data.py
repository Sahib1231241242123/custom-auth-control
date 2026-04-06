from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import AccessRule, Action, AppUser, Resource, Role, UserRole
from core.security import make_password_hash


class Command(BaseCommand):
    help = "Заполняет БД тестовыми данными для демонстрации auth/acl."

    @transaction.atomic
    def handle(self, *args, **options):
        role_admin, _ = Role.objects.get_or_create(
            code="admin",
            defaults={"name": "Administrator", "description": "Полный доступ"},
        )
        role_manager, _ = Role.objects.get_or_create(
            code="manager",
            defaults={"name": "Manager", "description": "Работа с отчетами"},
        )
        role_viewer, _ = Role.objects.get_or_create(
            code="viewer",
            defaults={"name": "Viewer", "description": "Только чтение проектов"},
        )

        action_read, _ = Action.objects.get_or_create(
            code="read",
            defaults={"name": "Read", "description": "Чтение"},
        )
        action_write, _ = Action.objects.get_or_create(
            code="write",
            defaults={"name": "Write", "description": "Создание/изменение"},
        )
        action_manage, _ = Action.objects.get_or_create(
            code="manage",
            defaults={"name": "Manage", "description": "Управление ACL"},
        )

        resource_projects, _ = Resource.objects.get_or_create(
            code="mock_projects",
            defaults={"name": "Mock Projects", "description": "Список проектов"},
        )
        resource_reports, _ = Resource.objects.get_or_create(
            code="mock_reports",
            defaults={"name": "Mock Reports", "description": "Список отчетов"},
        )
        resource_acl, _ = Resource.objects.get_or_create(
            code="acl_rules",
            defaults={"name": "ACL Rules", "description": "Правила доступа"},
        )

        all_resources = [resource_projects, resource_reports, resource_acl]
        all_actions = [action_read, action_write, action_manage]
        for resource in all_resources:
            for action in all_actions:
                AccessRule.objects.get_or_create(
                    role=role_admin,
                    resource=resource,
                    action=action,
                    defaults={"is_allowed": True},
                )

        AccessRule.objects.get_or_create(
            role=role_manager,
            resource=resource_projects,
            action=action_read,
            defaults={"is_allowed": True},
        )
        AccessRule.objects.get_or_create(
            role=role_manager,
            resource=resource_reports,
            action=action_read,
            defaults={"is_allowed": True},
        )
        AccessRule.objects.get_or_create(
            role=role_manager,
            resource=resource_reports,
            action=action_write,
            defaults={"is_allowed": True},
        )

        AccessRule.objects.get_or_create(
            role=role_viewer,
            resource=resource_projects,
            action=action_read,
            defaults={"is_allowed": True},
        )

        users = [
            (
                "admin@example.com",
                "Admin123!",
                "Admin",
                "User",
                "",
                role_admin,
            ),
            (
                "manager@example.com",
                "Manager123!",
                "Manager",
                "User",
                "",
                role_manager,
            ),
            (
                "viewer@example.com",
                "Viewer123!",
                "Viewer",
                "User",
                "",
                role_viewer,
            ),
        ]
        for email, password, first_name, last_name, patronymic, role in users:
            user, created = AppUser.objects.get_or_create(
                email=email,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "patronymic": patronymic,
                    "password_hash": make_password_hash(password),
                    "is_active": True,
                },
            )
            if not created and not user.password_hash:
                user.password_hash = make_password_hash(password)
                user.save(update_fields=["password_hash"])
            UserRole.objects.get_or_create(user=user, role=role)

        self.stdout.write(self.style.SUCCESS("Demo data успешно загружены."))
