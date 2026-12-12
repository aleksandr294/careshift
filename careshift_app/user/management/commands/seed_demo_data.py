import os

from django.core.management.base import BaseCommand, CommandError

from user.enums import UserRoleChoices
from user.models import User

DEMO_USERS = (
    {
        "email": "admin@example.com",
        "full_name": "Demo Admin",
        "role": UserRoleChoices.ADMIN,
        "is_superuser": True,
        "is_staff": True,
        "password_env": "DEMO_ADMIN_PASSWORD",
    },
    {
        "email": "caregiver@example.com",
        "full_name": "Demo Caregiver",
        "role": UserRoleChoices.CAREGIVER,
        "is_staff": True,
        "password_env": "DEMO_CAREGIVER_PASSWORD",
    },
    {
        "email": "patient@example.com",
        "full_name": "Demo Patient",
        "role": UserRoleChoices.PATIENT,
        "password_env": "DEMO_PATIENT_PASSWORD",
    },
)


class Command(BaseCommand):
    help = "Create demo users. Passwords are read from DEMO_ADMIN_PASSWORD, DEMO_CAREGIVER_PASSWORD, DEMO_PATIENT_PASSWORD."

    def handle(self, *args, **options) -> None:
        missing = [item["password_env"] for item in DEMO_USERS if not os.environ.get(item["password_env"])]
        if missing:
            raise CommandError(f"Set environment variables: {', '.join(missing)}")

        for item in DEMO_USERS:
            fields = {key: value for key, value in item.items() if key not in ("email", "password_env")}
            user, created = User.objects.get_or_create(email=item["email"], defaults=fields)
            if created:
                user.set_password(os.environ[item["password_env"]])
                user.save()
            self.stdout.write(f"{'Created' if created else 'Exists'}: {item['email']}")
