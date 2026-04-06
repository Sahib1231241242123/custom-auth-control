from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from core.models import AccessRule, Action, AppUser, Resource, Role, UserRole
from core.security import make_password_hash


class AuthACLFlowTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.role_admin = Role.objects.create(code="admin", name="Admin")
        cls.role_manager = Role.objects.create(code="manager", name="Manager")
        cls.role_viewer = Role.objects.create(code="viewer", name="Viewer")

        cls.action_read = Action.objects.create(code="read", name="Read")
        cls.action_write = Action.objects.create(code="write", name="Write")
        cls.action_manage = Action.objects.create(code="manage", name="Manage")

        cls.resource_projects = Resource.objects.create(
            code="mock_projects", name="Mock projects"
        )
        cls.resource_reports = Resource.objects.create(
            code="mock_reports", name="Mock reports"
        )
        cls.resource_acl = Resource.objects.create(code="acl_rules", name="ACL rules")

        for resource in [cls.resource_projects, cls.resource_reports, cls.resource_acl]:
            for action in [cls.action_read, cls.action_write, cls.action_manage]:
                AccessRule.objects.create(
                    role=cls.role_admin,
                    resource=resource,
                    action=action,
                    is_allowed=True,
                )

        AccessRule.objects.create(
            role=cls.role_manager,
            resource=cls.resource_projects,
            action=cls.action_read,
            is_allowed=True,
        )
        AccessRule.objects.create(
            role=cls.role_manager,
            resource=cls.resource_reports,
            action=cls.action_read,
            is_allowed=True,
        )
        AccessRule.objects.create(
            role=cls.role_manager,
            resource=cls.resource_reports,
            action=cls.action_write,
            is_allowed=True,
        )

        AccessRule.objects.create(
            role=cls.role_viewer,
            resource=cls.resource_projects,
            action=cls.action_read,
            is_allowed=True,
        )

        cls.admin = AppUser.objects.create(
            first_name="Admin",
            last_name="User",
            email="admin@example.com",
            password_hash=make_password_hash("Admin123!"),
        )
        cls.viewer = AppUser.objects.create(
            first_name="Viewer",
            last_name="User",
            email="viewer@example.com",
            password_hash=make_password_hash("Viewer123!"),
        )
        cls.manager = AppUser.objects.create(
            first_name="Manager",
            last_name="User",
            email="manager@example.com",
            password_hash=make_password_hash("Manager123!"),
        )
        UserRole.objects.create(user=cls.admin, role=cls.role_admin)
        UserRole.objects.create(user=cls.viewer, role=cls.role_viewer)
        UserRole.objects.create(user=cls.manager, role=cls.role_manager)

    def login(self, email: str, password: str) -> str:
        response = self.client.post(
            reverse("login"),
            {"email": email, "password": password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data["token"]

    def test_401_and_403_behavior(self):
        unauthenticated = self.client.get(reverse("mock-projects"))
        self.assertEqual(unauthenticated.status_code, status.HTTP_401_UNAUTHORIZED)

        token = self.login("viewer@example.com", "Viewer123!")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        allowed = self.client.get(reverse("mock-projects"))
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)

        forbidden = self.client.post(reverse("mock-reports"), {"title": "new"})
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_manage_access_rules(self):
        token = self.login("admin@example.com", "Admin123!")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        response = self.client.get(reverse("access-rules"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

        create_response = self.client.post(
            reverse("access-rules"),
            {
                "role": "viewer",
                "resource": "mock_reports",
                "action": "read",
                "is_allowed": True,
            },
            format="json",
        )
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)

    def test_soft_delete_blocks_next_login(self):
        token = self.login("manager@example.com", "Manager123!")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        delete_response = self.client.delete(reverse("profile"))
        self.assertEqual(delete_response.status_code, status.HTTP_200_OK)

        self.client.credentials()
        login_response = self.client.post(
            reverse("login"),
            {"email": "manager@example.com", "password": "Manager123!"},
            format="json",
        )
        self.assertEqual(login_response.status_code, status.HTTP_400_BAD_REQUEST)
