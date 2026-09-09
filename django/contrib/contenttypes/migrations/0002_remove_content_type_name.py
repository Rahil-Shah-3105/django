from django.db import migrations, models
import logging
logger = logging.getLogger("django.contrib.auth")


def add_legacy_name(apps, schema_editor):
    alias = schema_editor.connection.alias
    logger.info("ENTERING: add_legacy_name() method")
    ContentType = apps.get_model("contenttypes", "ContentType")
    for ct in ContentType.objects.using(alias):
        try:
            ct.name = apps.get_model(ct.app_label, ct.model)._meta.object_name
        except LookupError:
            ct.name = ct.model
            logger.info("add_legacy_name(apps,schema_editor)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", apps, schema_editor)
            logger.warning("add_legacy_name(apps,schema_editor)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", apps, schema_editor)
        ct.save()


class Migration(migrations.Migration):
    dependencies = [
        ("contenttypes", "0001_initial"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="contenttype",
            options={
                "verbose_name": "content type",
                "verbose_name_plural": "content types",
            },
        ),
        migrations.AlterField(
            model_name="contenttype",
            name="name",
            field=models.CharField(max_length=100, null=True),
        ),
        migrations.RunPython(
            migrations.RunPython.noop,
            add_legacy_name,
            hints={"model_name": "contenttype"},
        ),
        migrations.RemoveField(
            model_name="contenttype",
            name="name",
        ),
    ]
