from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import Q

from accounts.models import User


class Command(BaseCommand):
    help = "Create the first Groomix Factory Admin account."

    def handle(self, *args, **options):
        if User.objects.filter(role=User.Role.ADMIN).exists():
            raise CommandError("A Factory Admin already exists; refusing to create another.")

        email = input("Email: ").strip().lower()
        try:
            validate_email(email)
        except ValidationError as error:
            raise CommandError("Enter a valid email address.") from error

        first_name = input("First name: ").strip()
        last_name = input("Last name: ").strip()
        if not first_name or not last_name:
            raise CommandError("First name and last name are required.")
        if User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists():
            raise CommandError("An account with that email already exists.")

        password = getpass("Password: ")
        password_confirmation = getpass("Password (again): ")
        if password != password_confirmation:
            raise CommandError("The passwords did not match.")

        user = User(
            username=email,
            email=email,
            first_name=first_name,
            last_name=last_name,
            role=User.Role.ADMIN,
            is_approved=True,
        )
        try:
            validate_password(password, user=user)
        except ValidationError as error:
            raise CommandError("The password does not meet the configured requirements.") from error

        user.set_password(password)
        try:
            with transaction.atomic():
                if User.objects.filter(role=User.Role.ADMIN).exists():
                    raise CommandError("A Factory Admin already exists; refusing to create another.")
                user.save(force_insert=True)
        except IntegrityError as error:
            raise CommandError("An account with that email already exists.") from error

        self.stdout.write(self.style.SUCCESS(f"Factory Admin account created for {email}."))
