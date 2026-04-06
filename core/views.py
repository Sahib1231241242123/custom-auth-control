from django.db import IntegrityError
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import AccessRule, Action, Resource, Role, UserRole, UserSession
from core.permissions import HasResourceAccess
from core.security import generate_token_pair, token_expiry
from core.serializers import (
    AccessRuleSerializer,
    LoginSerializer,
    ProfileSerializer,
    RegisterSerializer,
    UserRoleSerializer,
)
from core.services import get_user_effective_rules, revoke_all_user_sessions, user_has_access


def user_payload(user) -> dict:
    return {
        "id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "patronymic": user.patronymic,
        "email": user.email,
        "is_active": user.is_active,
        "roles": sorted(user.role_codes),
    }


class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        default_role = Role.objects.filter(code="viewer").first()
        if default_role:
            UserRole.objects.get_or_create(user=user, role=default_role)
        return Response(user_payload(user), status=status.HTTP_201_CREATED)


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]

        plain_token, token_hash = generate_token_pair()
        session = UserSession.objects.create(
            user=user,
            token_hash=token_hash,
            expires_at=token_expiry(),
        )

        return Response(
            {
                "token": plain_token,
                "token_type": "Bearer",
                "expires_at": session.expires_at,
                "user": user_payload(user),
                "effective_rules": get_user_effective_rules(user),
            },
            status=status.HTTP_200_OK,
        )


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        session = request.auth
        if session and session.revoked_at is None:
            session.revoked_at = timezone.now()
            session.save(update_fields=["revoked_at"])
        return Response({"detail": "Logout выполнен."}, status=status.HTTP_200_OK)


class ProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = ProfileSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(ProfileSerializer(user).data, status=status.HTTP_200_OK)

    def delete(self, request):
        user = request.user
        user.soft_delete()
        revoke_all_user_sessions(user.id)
        return Response(
            {
                "detail": "Аккаунт деактивирован (soft delete).",
                "is_active": False,
            },
            status=status.HTTP_200_OK,
        )


class AccessMetaAPIView(APIView):
    permission_classes = [IsAuthenticated, HasResourceAccess]
    required_resource = "acl_rules"
    required_action = "manage"

    def get(self, request):
        return Response(
            {
                "roles": list(Role.objects.values_list("code", flat=True)),
                "resources": list(Resource.objects.values_list("code", flat=True)),
                "actions": list(Action.objects.values_list("code", flat=True)),
            }
        )


class AccessRuleListCreateAPIView(generics.ListCreateAPIView):
    queryset = AccessRule.objects.select_related("role", "resource", "action").all()
    serializer_class = AccessRuleSerializer
    permission_classes = [IsAuthenticated, HasResourceAccess]
    required_resource = "acl_rules"
    required_action = "manage"


class AccessRuleDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = AccessRule.objects.select_related("role", "resource", "action").all()
    serializer_class = AccessRuleSerializer
    permission_classes = [IsAuthenticated, HasResourceAccess]
    required_resource = "acl_rules"
    required_action = "manage"


class UserRoleListCreateAPIView(generics.ListCreateAPIView):
    queryset = UserRole.objects.select_related("user", "role").all()
    serializer_class = UserRoleSerializer
    permission_classes = [IsAuthenticated, HasResourceAccess]
    required_resource = "acl_rules"
    required_action = "manage"

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user_role = serializer.save()
        except IntegrityError:
            return Response(
                {"detail": "Роль уже назначена пользователю."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            self.get_serializer(user_role).data,
            status=status.HTTP_201_CREATED,
        )


class UserRoleDetailAPIView(generics.DestroyAPIView):
    queryset = UserRole.objects.select_related("user", "role").all()
    serializer_class = UserRoleSerializer
    permission_classes = [IsAuthenticated, HasResourceAccess]
    required_resource = "acl_rules"
    required_action = "manage"


class MockProjectsAPIView(APIView):
    permission_classes = [IsAuthenticated, HasResourceAccess]
    required_resource = "mock_projects"
    required_action = "read"

    def get(self, request):
        data = [
            {"id": 1, "name": "CRM Migration", "status": "active"},
            {"id": 2, "name": "Analytics Dashboard", "status": "planning"},
            {"id": 3, "name": "Mobile App MVP", "status": "done"},
        ]
        return Response(data)


class MockReportsAPIView(APIView):
    permission_classes = [IsAuthenticated, HasResourceAccess]
    required_resource = "mock_reports"
    required_action = "read"

    def get(self, request):
        data = [
            {"id": "R-100", "title": "Q1 Sales", "owner": "finance"},
            {"id": "R-200", "title": "Hiring Pipeline", "owner": "hr"},
        ]
        return Response(data)

    def post(self, request):
        if not user_has_access(request.user, "mock_reports", "write"):
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        return Response(
            {
                "detail": "Mock report created.",
                "payload": request.data,
            },
            status=status.HTTP_201_CREATED,
        )
