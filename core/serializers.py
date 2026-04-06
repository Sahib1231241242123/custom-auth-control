from rest_framework import serializers

from core.models import AccessRule, Action, AppUser, Resource, Role, UserRole
from core.security import make_password_hash, verify_password


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_repeat = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = AppUser
        fields = [
            "id",
            "first_name",
            "last_name",
            "patronymic",
            "email",
            "password",
            "password_repeat",
        ]
        read_only_fields = ["id"]

    def validate_email(self, value: str) -> str:
        email = value.lower().strip()
        if AppUser.objects.filter(email=email).exists():
            raise serializers.ValidationError("Пользователь с таким email уже существует.")
        return email

    def validate(self, attrs):
        if attrs["password"] != attrs["password_repeat"]:
            raise serializers.ValidationError({"password_repeat": "Пароли не совпадают."})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        validated_data.pop("password_repeat")
        validated_data["password_hash"] = make_password_hash(password)
        return AppUser.objects.create(**validated_data)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs["email"].lower().strip()
        password = attrs["password"]
        user = AppUser.objects.filter(email=email).first()
        if not user or not user.is_active:
            raise serializers.ValidationError("Неверный email или пароль.")
        if not verify_password(password, user.password_hash):
            raise serializers.ValidationError("Неверный email или пароль.")
        attrs["user"] = user
        return attrs


class ProfileSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=8)
    password_repeat = serializers.CharField(write_only=True, required=False, min_length=8)

    class Meta:
        model = AppUser
        fields = [
            "id",
            "first_name",
            "last_name",
            "patronymic",
            "email",
            "is_active",
            "password",
            "password_repeat",
        ]
        read_only_fields = ["id", "is_active"]

    def validate_email(self, value: str) -> str:
        email = value.lower().strip()
        user = self.instance
        qs = AppUser.objects.filter(email=email)
        if user is not None:
            qs = qs.exclude(id=user.id)
        if qs.exists():
            raise serializers.ValidationError("Пользователь с таким email уже существует.")
        return email

    def validate(self, attrs):
        password = attrs.get("password")
        repeat = attrs.get("password_repeat")
        if password or repeat:
            if password != repeat:
                raise serializers.ValidationError({"password_repeat": "Пароли не совпадают."})
        return attrs

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        validated_data.pop("password_repeat", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.password_hash = make_password_hash(password)
        instance.save()
        return instance


class AccessRuleSerializer(serializers.ModelSerializer):
    role = serializers.SlugRelatedField(slug_field="code", queryset=Role.objects.all())
    resource = serializers.SlugRelatedField(
        slug_field="code", queryset=Resource.objects.all()
    )
    action = serializers.SlugRelatedField(slug_field="code", queryset=Action.objects.all())

    class Meta:
        model = AccessRule
        fields = [
            "id",
            "role",
            "resource",
            "action",
            "is_allowed",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class UserRoleSerializer(serializers.ModelSerializer):
    user = serializers.SlugRelatedField(slug_field="email", queryset=AppUser.objects.all())
    role = serializers.SlugRelatedField(slug_field="code", queryset=Role.objects.all())

    class Meta:
        model = UserRole
        fields = ["id", "user", "role", "assigned_at"]
        read_only_fields = ["id", "assigned_at"]
