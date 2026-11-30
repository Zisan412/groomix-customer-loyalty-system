from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Factory Admin"
        WHOLESALER = "WHOLESALER", "Wholesaler"

    class SecurityQuestion(models.TextChoices):
        FIRST_SCHOOL = "What was the name of your first school?", "What was the name of your first school?"
        FIRST_PET = "What was the name of your first pet?", "What was the name of your first pet?"
        BIRTH_CITY = "In what city were you born?", "In what city were you born?"
        CHILDHOOD_STREET = "What was the name of the street where you grew up?", "What was the name of the street where you grew up?"
        CHILDHOOD_FRIEND = "What was the first name of your childhood best friend?", "What was the first name of your childhood best friend?"
        FIRST_PET_NAME = "What was your first pet's name?", "What was your first pet's name?"
        CHILDHOOD_BEST_FRIEND = "What is the name of your childhood best friend?", "What is the name of your childhood best friend?"
        CHILDHOOD_PLACE = "What is your favourite childhood place?", "What is your favourite childhood place?"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.WHOLESALER)
    email = models.EmailField(unique=True)
    business_name = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    is_approved = models.BooleanField(default=True)
    security_question = models.CharField(max_length=150, choices=SecurityQuestion.choices, blank=True)
    security_answer_hash = models.CharField(max_length=128, blank=True)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
            self.is_approved = True
        super().save(*args, **kwargs)

    @property
    def is_factory_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def __str__(self):
        return self.business_name or self.username


class PasswordResetChallenge(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="password_reset_challenges",
    )
    challenge_hash = models.CharField(max_length=64, unique=True)
    reset_token_hash = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    verified_at = models.DateTimeField(blank=True, null=True)
    used_at = models.DateTimeField(blank=True, null=True)
