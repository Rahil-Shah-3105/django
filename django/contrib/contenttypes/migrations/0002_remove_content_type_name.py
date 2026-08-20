from django.db import migrations, models
import logging
logger = logging.getLogger("django.contrib.auth")


def add_legacy_name(apps, schema_editor):
    logger.debug(">>> Entering add_legacy_name(apps=%s,schema_editor=%s)", apps, schema_editor)
    alias = schema_editor.connection.alias
    ContentType = apps.get_model("contenttypes", "ContentType")
    logger.debug("add_legacy_name(apps=%s,schema_editor=%s): alias → %s", apps, schema_editor, alias)
    logger.debug("add_legacy_name(apps=%s,schema_editor=%s): ContentType → %s", apps, schema_editor, ContentType)
    for ct in ContentType.objects.using(alias):
        try:
            ct.name = apps.get_model(ct.app_label, ct.model)._meta.object_name
            logger.info("add_legacy_name(apps,schema_editor)=%s,%s: database operation took %s ms", apps, schema_editor, int((time.time() - __log_start) * 1000))
            import time; __log_start = time.time()
        except LookupError:
            ct.name = ct.model
            logger.error("Exception in add_legacy_name(apps=%s,schema_editor=%s)", apps, schema_editor, exc_info=True)
            logger.info("add_legacy_name(apps,schema_editor)=%s,%s: save operation took %s ms", apps, schema_editor, int((time.time() - __log_start) * 1000))
            logger.debug("add_legacy_name(apps=%s,schema_editor=%s): ct.name → %s", apps, schema_editor, ct.name)
        ct.save()

        logger.debug("<<< Exiting add_legacy_name(apps=%s,schema_editor=%s)", apps, schema_editor)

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
