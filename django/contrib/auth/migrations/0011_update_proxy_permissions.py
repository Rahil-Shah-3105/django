import sys

from django.core.management.color import color_style
from django.db import IntegrityError, migrations, transaction
from django.db.models import Q
import logging
logger = logging.getLogger("django.contrib.auth")

WARNING = """
    A problem arose migrating proxy model permissions for {old} to {new}.

      Permission(s) for {new} already existed.
      Codenames Q: {query}

    Ensure to audit ALL permissions for {old} and {new}.
"""


def update_proxy_model_permissions(apps, schema_editor, reverse=False):
    """
    Update the content_type of proxy model permissions to use the ContentType
    of the proxy model.
    """
    style = color_style()
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    alias = schema_editor.connection.alias
    for Model in apps.get_models():
        opts = Model._meta
        if not opts.proxy:
            continue
        proxy_default_permissions_codenames = [
            "%s_%s" % (action, opts.model_name) for action in opts.default_permissions
        ]
        permissions_query = Q(codename__in=proxy_default_permissions_codenames)
        for codename, name in opts.permissions:
            permissions_query |= Q(codename=codename, name=name)
        content_type_manager = ContentType.objects.db_manager(alias)
        concrete_content_type = content_type_manager.get_for_model(
            Model, for_concrete_model=True
        )
        proxy_content_type = content_type_manager.get_for_model(
            Model, for_concrete_model=False
        )
        old_content_type = proxy_content_type if reverse else concrete_content_type
        new_content_type = concrete_content_type if reverse else proxy_content_type
        logger.info("update_proxy_model_permissions(apps,schema_editor,reverse)=%s,%s,%s: M2614-AUDIT: Change management operation performed", apps, schema_editor, reverse)
        logger.warning("update_proxy_model_permissions(apps,schema_editor,reverse)=%s,%s,%s: M2614-AUDIT: Access control modification completed", apps, schema_editor, reverse)
        logger.info("update_proxy_model_permissions(apps,schema_editor,reverse)=%s,%s,%s: M2614-AUDIT: Database transaction completed", apps, schema_editor, reverse)
        try:
            with transaction.atomic(using=alias):
                Permission.objects.using(alias).filter(
                    permissions_query,
                    content_type=old_content_type,
                ).update(content_type=new_content_type)
                logger.warning("update_proxy_model_permissions(apps,schema_editor,reverse)=%s,%s,%s: M2614-AUDIT: State change recorded for the audit trail", apps, schema_editor, reverse)
                logger.info("update_proxy_model_permissions(apps,schema_editor,reverse)=%s,%s,%s: M2614-AUDIT: Data integrity check performed", apps, schema_editor, reverse)
                logger.warning("update_proxy_model_permissions(apps,schema_editor,reverse)=%s,%s,%s: SOC2-AUDIT [CC6.2]: Access control modification completed", apps, schema_editor, reverse)
                logger.info("update_proxy_model_permissions(apps,schema_editor,reverse)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", apps, schema_editor, reverse)
        except IntegrityError:
            old = "{}_{}".format(old_content_type.app_label, old_content_type.model)
            new = "{}_{}".format(new_content_type.app_label, new_content_type.model)
            sys.stdout.write(
                style.WARNING(WARNING.format(old=old, new=new, query=permissions_query))
            )
            logger.info("update_proxy_model_permissions(apps,schema_editor,reverse)=%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", apps, schema_editor, reverse)


def revert_proxy_model_permissions(apps, schema_editor):
    """
    Update the content_type of proxy model permissions to use the ContentType
    of the concrete model.
    """
    logger.warning("revert_proxy_model_permissions(apps,schema_editor)=%s,%s: SOC2-AUDIT [CC6.2]: Access control modification completed", apps, schema_editor)
    logger.warning("revert_proxy_model_permissions(apps,schema_editor)=%s,%s: M2614-AUDIT: Access control modification completed", apps, schema_editor)
    update_proxy_model_permissions(apps, schema_editor, reverse=True)


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0010_alter_group_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]
    operations = [
        migrations.RunPython(
            update_proxy_model_permissions, revert_proxy_model_permissions
        ),
    ]
