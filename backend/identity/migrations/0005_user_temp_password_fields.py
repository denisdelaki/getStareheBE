# Generated migration adding temporary password expiry and forced password change flags.

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("identity", "0004_user_role"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="must_change_password",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="user",
            name="temp_password_expires_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
