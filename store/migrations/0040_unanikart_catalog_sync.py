from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("store", "0039_mocktestexam_mocktestsubject_mocktestattempt_and_more")]

    operations = [
        migrations.AddField("category", "is_active", models.BooleanField(db_index=True, default=True)),
        migrations.AddField("category", "unanikart_managed", models.BooleanField(db_index=True, default=False)),
        migrations.AddField("subject", "unanikart_managed", models.BooleanField(db_index=True, default=False)),
        migrations.AddField("book", "unanikart_id", models.CharField(blank=True, db_index=True, max_length=160, null=True, unique=True)),
        migrations.AddField("book", "unanikart_rate", models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)),
        migrations.AddField("book", "dimension", models.CharField(blank=True, max_length=120)),
        migrations.AddField("book", "quantity_unit", models.CharField(blank=True, max_length=30)),
        migrations.AddField("book", "publisher", models.CharField(blank=True, max_length=200)),
        migrations.AddField("book", "edition", models.CharField(blank=True, max_length=120)),
        migrations.AddField("book", "language", models.CharField(blank=True, max_length=80)),
        migrations.AddField("book", "ncims_syllabus_book", models.BooleanField(default=False)),
        migrations.AddField("book", "unanikart_cover_url", models.URLField(blank=True, max_length=1000)),
        migrations.AddField("book", "unanikart_cover_urls", models.JSONField(blank=True, default=list)),
    ]
