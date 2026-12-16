from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0005_experience_booking"),
    ]

    operations = [
        migrations.AddField(
            model_name="room",
            name="images",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
