from django.db import models
from django.utils import timezone


class AppUser(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    patronymic = models.CharField(max_length=100, blank=True)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "app_users"
        ordering = ["id"]

    def __str__(self) -> str:
        return self.email

    @property
    def is_authenticated(self) -> bool:
        return True

    @property
    def is_anonymous(self) -> bool:
        return False

    @property
    def role_codes(self) -> set[str]:
        return {item.role.code for item in self.user_roles.select_related("role")}

    @property
    def is_admin(self) -> bool:
        return "admin" in self.role_codes

    def soft_delete(self) -> None:
        self.is_active = False
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_active", "deleted_at", "updated_at"])


class UserSession(models.Model):
    user = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="sessions",
    )
    token_hash = models.CharField(max_length=64, unique=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    last_used_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_sessions"
        ordering = ["-issued_at"]

    def __str__(self) -> str:
        return f"session:{self.user_id}:{self.id}"

    @property
    def is_valid(self) -> bool:
        now = timezone.now()
        return self.revoked_at is None and self.expires_at > now and self.user.is_active


class Role(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "roles"
        ordering = ["id"]

    def __str__(self) -> str:
        return self.code


class Resource(models.Model):
    code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "resources"
        ordering = ["id"]

    def __str__(self) -> str:
        return self.code


class Action(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "actions"
        ordering = ["id"]

    def __str__(self) -> str:
        return self.code


class AccessRule(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="access_rules")
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE, related_name="access_rules")
    action = models.ForeignKey(Action, on_delete=models.CASCADE, related_name="access_rules")
    is_allowed = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "access_rules"
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["role", "resource", "action"],
                name="unique_rule_per_role_resource_action",
            )
        ]

    def __str__(self) -> str:
        return f"{self.role.code}:{self.resource.code}:{self.action.code}"


class UserRole(models.Model):
    user = models.ForeignKey(AppUser, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="user_roles")
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user_roles"
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["user", "role"], name="unique_user_role")
        ]

    def __str__(self) -> str:
        return f"{self.user.email}:{self.role.code}"
