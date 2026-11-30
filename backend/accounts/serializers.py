from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User
from .security import normalize_security_answer


class UserSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = User
        fields = [
            "id", "username", "email", "first_name", "last_name", "role",
            "role_display", "business_name", "phone", "address", "is_approved",
        ]
        read_only_fields = ["id", "role", "role_display", "is_approved"]


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    security_question = serializers.ChoiceField(choices=User.SecurityQuestion.choices)
    security_answer = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        min_length=3,
        max_length=128,
    )

    class Meta:
        model = User
        fields = [
            "email",
            "password",
            "first_name",
            "last_name",
            "business_name",
            "phone",
            "address",
            "security_question",
            "security_answer",
        ]

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("user with this email already exists.")
        return email

    def validate_security_answer(self, value):
        answer = normalize_security_answer(value)
        if len(answer) < 3:
            raise serializers.ValidationError("Enter an answer with at least 3 non-space characters.")
        return answer

    def create(self, validated_data):
        email = validated_data["email"]
        security_question = validated_data.pop("security_question")
        security_answer = validated_data.pop("security_answer")
        return User.objects.create_user(
            username=email,
            email=email,
            role=User.Role.WHOLESALER,
            is_approved=True,
            security_question=security_question,
            security_answer_hash=make_password(security_answer),
            **{key: value for key, value in validated_data.items() if key != "email"},
        )


class EmailTokenObtainPairSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        from django.contrib.auth import authenticate
        from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

        from .models import User

        user_record = User.objects.filter(email__iexact=attrs["email"]).first()
        user = authenticate(
            request=self.context.get("request"),
            username=user_record.username if user_record else attrs["email"].lower(),
            password=attrs["password"],
        )
        if not user or not user.is_active:
            raise serializers.ValidationError("Email or password is incorrect.")
        if user.role == User.Role.WHOLESALER and not user.is_approved:
            raise serializers.ValidationError("This wholesaler account is awaiting approval.")
        token = TokenObtainPairSerializer.get_token(user)
        data = {"refresh": str(token), "access": str(token.access_token)}
        data["user"] = UserSerializer(user).data
        return data


class SecurityQuestionSetupSerializer(serializers.Serializer):
    question = serializers.ChoiceField(choices=User.SecurityQuestion.choices)
    answer = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        min_length=3,
        max_length=128,
    )

    def validate_answer(self, value):
        answer = normalize_security_answer(value)
        if len(answer) < 3:
            raise serializers.ValidationError("Enter an answer with at least 3 non-space characters.")
        return answer


class PasswordResetQuestionSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetVerifySerializer(serializers.Serializer):
    challenge_id = serializers.CharField(max_length=100)
    answer = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        min_length=1,
        max_length=128,
    )

    def validate_answer(self, value):
        return normalize_security_answer(value)


class PasswordResetConfirmSerializer(serializers.Serializer):
    reset_token = serializers.CharField(max_length=100)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
