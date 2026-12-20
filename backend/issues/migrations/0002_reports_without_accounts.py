from django.conf import settings
from django.db import migrations, models


def fill_reporter_keys(apps, schema_editor):
    """Existing reports and confirmations were all made by logged-in users."""
    for name, field in [("Issue", "reported_by_id"), ("IssueConfirmation", "user_id")]:
        model = apps.get_model("issues", name)
        for item in model.objects.all():
            item.reporter_key = f"user:{getattr(item, field)}"
            item.save(update_fields=["reporter_key"])


class Migration(migrations.Migration):
    dependencies = [
        ("issues", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            "issue",
            "reported_by",
            models.ForeignKey(
                blank=True,
                null=True,
                on_delete=models.deletion.PROTECT,
                related_name="reported_issues",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AlterField(
            "issueupdate",
            "changed_by",
            models.ForeignKey(
                blank=True,
                null=True,
                on_delete=models.deletion.PROTECT,
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            "issue",
            "reporter_key",
            models.CharField(default="", editable=False, max_length=60),
            preserve_default=False,
        ),
        migrations.AddField(
            "issueconfirmation",
            "reporter_key",
            models.CharField(default="", editable=False, max_length=60),
            preserve_default=False,
        ),
        migrations.RunPython(fill_reporter_keys, migrations.RunPython.noop),
        # Add the new rule before dropping the old one: MySQL needs an index on issue.
        migrations.AddConstraint(
            "issueconfirmation",
            models.UniqueConstraint(
                fields=("issue", "reporter_key"), name="one_confirmation_per_reporter"
            ),
        ),
        migrations.RemoveConstraint("issueconfirmation", "one_confirmation_per_user"),
        migrations.RemoveField("issueconfirmation", "user"),
    ]
