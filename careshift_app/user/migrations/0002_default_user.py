from django.db import migrations


class Migration(migrations.Migration):
    """Formerly created demo accounts. Kept as a no-op to preserve migration history.

    Use ``python manage.py seed_demo_data`` to create demo users.
    """

    dependencies = [
        ("user", "0001_initial"),
    ]

    operations = []
