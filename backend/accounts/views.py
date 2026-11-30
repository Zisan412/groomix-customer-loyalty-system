import secrets
from datetime import timedelta

from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from .models import PasswordResetChallenge, User
from .security import hash_reset_token, normalize_security_answer
from .serializers import (
    EmailTokenObtainPairSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetQuestionSerializer,
    PasswordResetVerifySerializer,
    RegistrationSerializer,
    SecurityQuestionSetupSerializer,
    UserSerializer,
)

PASSWORD_RESET_CHALLENGE_MINUTES = 10
PASSWORD_RESET_ATTEMPT_LIMIT = 5
PASSWORD_RESET_ATTEMPT_WINDOW = timedelta(hours=1)
PASSWORD_RESET_UNAVAILABLE_MESSAGE = (
    "If an account with a configured security question exists, its question can be used."
)
PASSWORD_RESET_INVALID_MESSAGE = "The answer is incorrect or the reset request is invalid."


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]


class LoginView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer
    permission_classes = [permissions.AllowAny]


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class LogoutView(APIView):
    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response({"detail": "Refresh token is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            return Response({"detail": "Refresh token is invalid or expired."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_205_RESET_CONTENT)


class SecurityQuestionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({
            "question": request.user.security_question or None,
            "questions": [
                {"value": value, "label": label}
                for value, label in User.SecurityQuestion.choices
            ],
        })

    def put(self, request):
        serializer = SecurityQuestionSetupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.security_question = serializer.validated_data["question"]
        user.security_answer_hash = make_password(serializer.validated_data["answer"])
        user.save(update_fields=["security_question", "security_answer_hash"])
        PasswordResetChallenge.objects.filter(user=user, used_at__isnull=True).update(used_at=timezone.now())
        return Response({"question": user.security_question, "detail": "Security question saved."})


class PasswordResetQuestionView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetQuestionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = User.objects.filter(email__iexact=email).first()
        if (
            user is None
            or not user.security_question
            or not user.security_answer_hash
        ):
            return Response({
                "challenge_id": None,
                "question": None,
                "detail": PASSWORD_RESET_UNAVAILABLE_MESSAGE,
            })

        challenge_id = secrets.token_urlsafe(32)
        now = timezone.now()
        with transaction.atomic():
            PasswordResetChallenge.objects.filter(
                user=user,
                used_at__isnull=True,
            ).update(used_at=now)
            PasswordResetChallenge.objects.create(
                user=user,
                challenge_hash=hash_reset_token(challenge_id),
                expires_at=now + timedelta(minutes=PASSWORD_RESET_CHALLENGE_MINUTES),
            )
        return Response({
            "challenge_id": challenge_id,
            "question": user.security_question,
            "detail": PASSWORD_RESET_UNAVAILABLE_MESSAGE,
        })


class PasswordResetVerifyView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        challenge = PasswordResetChallenge.objects.filter(
            challenge_hash=hash_reset_token(values["challenge_id"]),
        ).first()
        if challenge is None:
            return Response(
                {"detail": PASSWORD_RESET_INVALID_MESSAGE},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = None
        now = timezone.now()
        with transaction.atomic():
            challenge = PasswordResetChallenge.objects.select_for_update().filter(
                pk=challenge.pk,
            ).first()
            if (
                challenge is None
                or challenge.used_at is not None
                or challenge.verified_at is not None
                or challenge.expires_at <= now
            ):
                result = Response(
                    {"detail": PASSWORD_RESET_INVALID_MESSAGE},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            else:
                user = User.objects.select_for_update().get(pk=challenge.user_id)
                recent_attempts = PasswordResetChallenge.objects.filter(
                    user=user,
                    created_at__gte=now - PASSWORD_RESET_ATTEMPT_WINDOW,
                ).aggregate(total=Sum("attempts"))["total"] or 0
                if recent_attempts >= PASSWORD_RESET_ATTEMPT_LIMIT:
                    result = Response(
                        {"detail": "Too many incorrect answers. Start again later."},
                        status=status.HTTP_429_TOO_MANY_REQUESTS,
                    )
                elif not check_password(
                    values["answer"],
                    user.security_answer_hash,
                ):
                    challenge.attempts += 1
                    challenge.save(update_fields=["attempts"])
                    result = Response(
                        {"detail": PASSWORD_RESET_INVALID_MESSAGE},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                else:
                    reset_token = secrets.token_urlsafe(32)
                    challenge.reset_token_hash = hash_reset_token(reset_token)
                    challenge.verified_at = now
                    challenge.save(update_fields=["reset_token_hash", "verified_at"])
                    result = Response({"reset_token": reset_token})
        return result


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        now = timezone.now()
        with transaction.atomic():
            challenge = PasswordResetChallenge.objects.select_for_update().filter(
                reset_token_hash=hash_reset_token(values["reset_token"]),
            ).first()
            if (
                challenge is None
                or challenge.verified_at is None
                or challenge.used_at is not None
                or challenge.expires_at <= now
            ):
                return Response(
                    {"detail": PASSWORD_RESET_INVALID_MESSAGE},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user = User.objects.select_for_update().get(pk=challenge.user_id)
            try:
                validate_password(values["new_password"], user=user)
            except DjangoValidationError as error:
                raise serializers.ValidationError({"new_password": error.messages}) from error

            user.set_password(values["new_password"])
            user.save(update_fields=["password"])
            for outstanding_token in OutstandingToken.objects.filter(user=user):
                BlacklistedToken.objects.get_or_create(token=outstanding_token)
            challenge.used_at = now
            challenge.save(update_fields=["used_at"])
        return Response({"detail": "Password reset successful."})
