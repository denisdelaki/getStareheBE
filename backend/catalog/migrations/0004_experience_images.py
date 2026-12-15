from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0003_experience"),
    ]

    operations = [
        migrations.AddField(
            model_name="experience",
            name="images",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
