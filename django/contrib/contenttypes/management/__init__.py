import warnings

from django.apps import apps as global_apps
from django.db import DEFAULT_DB_ALIAS, IntegrityError, migrations, router, transaction
import logging
logger = logging.getLogger("django.contrib.auth")


class RenameContentType(migrations.RunPython):
    def __init__(self, app_label, old_model, new_model):
        logger.debug(">>> Entering __init__(app_label=%s,old_model=%s,new_model=%s)", app_label, old_model, new_model)
        self.app_label = app_label
        logger.debug("__init__(self=%s,app_label=%s,old_model=%s,new_model=%s): self.app_label → %s", self, app_label, old_model, new_model, self.app_label)
        self.old_model = old_model
        logger.debug("__init__(self=%s,app_label=%s,old_model=%s,new_model=%s): self.old_model → %s", self, app_label, old_model, new_model, self.old_model)
        self.new_model = new_model
        logger.debug("__init__(self=%s,app_label=%s,old_model=%s,new_model=%s): self.new_model → %s", self, app_label, old_model, new_model, self.new_model)
        super().__init__(self.rename_forward, self.rename_backward)
        logger.debug("<<< Exiting __init__(app_label=%s,old_model=%s,new_model=%s)", app_label, old_model, new_model)

    def _rename(self, apps, schema_editor, old_model, new_model):
        logger.debug(">>> Entering _rename(apps=%s,schema_editor=%s,old_model=%s,new_model=%s)", apps, schema_editor, old_model, new_model)
        import time; __log_start = time.time()
        ContentType = apps.get_model("contenttypes", "ContentType")
        logger.debug("_rename(apps=%s,schema_editor=%s,old_model=%s,new_model=%s): ContentType → %s", apps, schema_editor, old_model, new_model, ContentType)
        logger.debug("_rename(self=%s,apps=%s,schema_editor=%s,old_model=%s,new_model=%s): ContentType → %s", self, apps, schema_editor, old_model, new_model, ContentType)
        db = schema_editor.connection.alias
        if not router.allow_migrate_model(db, ContentType):
            logger.debug("<<< Exiting _rename(apps=%s,schema_editor=%s,old_model=%s,new_model=%s)", apps, schema_editor, old_model, new_model)
            return

        try:
            content_type = ContentType.objects.db_manager(db).get_by_natural_key(
                self.app_label, old_model
            )
        except ContentType.DoesNotExist:
            logger.error("Exception in _rename(apps=%s,schema_editor=%s,old_model=%s,new_model=%s)", apps, schema_editor, old_model, new_model, exc_info=True)
            pass
        else:
            content_type.model = new_model
            logger.debug("_rename(self=%s,apps=%s,schema_editor=%s,old_model=%s,new_model=%s): content_type.model → %s", self, apps, schema_editor, old_model, new_model, content_type.model)
            try:
                with transaction.atomic(using=db):
                    content_type.save(using=db, update_fields={"model"})
                    logger.info("_rename(apps,schema_editor,old_model,new_model)=%s,%s,%s,%s: save operation took %s ms", apps, schema_editor, old_model, new_model, int((time.time() - __log_start) * 1000))
            except IntegrityError:
                # Gracefully fallback if a stale content type causes a
                # conflict. Warn the user so they can run the
                # remove_stale_contenttypes management command.
                warnings.warn(
                    f"Could not rename content type '{self.app_label}.{old_model}' "
                    f"to '{new_model}' due to an existing conflicting content type. "
                    "Run 'remove_stale_contenttypes' to clean up stale entries.",
                    RuntimeWarning,
                )
                content_type.model = old_model
            else:
                # Clear the cache as the `get_by_natural_key()` call will cache
                # the renamed ContentType instance by its old model name.
                ContentType.objects.clear_cache()

    def rename_forward(self, apps, schema_editor):
        logger.debug(">>> Entering rename_forward(apps=%s,schema_editor=%s)", apps, schema_editor)
        self._rename(apps, schema_editor, self.old_model, self.new_model)
        logger.debug("<<< Exiting rename_forward(apps=%s,schema_editor=%s)", apps, schema_editor)

    def rename_backward(self, apps, schema_editor):
        logger.debug(">>> Entering rename_backward(apps=%s,schema_editor=%s)", apps, schema_editor)
        self._rename(apps, schema_editor, self.new_model, self.old_model)
        logger.debug("<<< Exiting rename_backward(apps=%s,schema_editor=%s)", apps, schema_editor)


def inject_rename_contenttypes_operations(
    plan=None, apps=global_apps, using=DEFAULT_DB_ALIAS, **kwargs
):
    """
    Insert a `RenameContentType` operation after every planned `RenameModel`
    operation.
    """
    if plan is None:
        return

    # Determine whether or not the ContentType model is available.
    try:
        ContentType = apps.get_model("contenttypes", "ContentType")
    except LookupError:
        available = False
    else:
        if not router.allow_migrate_model(using, ContentType):
            return
        available = True

    for migration, backward in plan:
        if (migration.app_label, migration.name) == ("contenttypes", "0001_initial"):
            # There's no point in going forward if the initial contenttypes
            # migration is unapplied as the ContentType model will be
            # unavailable from this point.
            if backward:
                break
            else:
                available = True
                continue
        # The ContentType model is not available yet.
        if not available:
            continue
        inserts = []
        for index, operation in enumerate(migration.operations):
            if isinstance(operation, migrations.RenameModel):
                operation = RenameContentType(
                    migration.app_label,
                    operation.old_name_lower,
                    operation.new_name_lower,
                )
                inserts.append((index + 1, operation))
        for inserted, (index, operation) in enumerate(inserts):
            migration.operations.insert(inserted + index, operation)


def create_contenttypes(
    app_config,
    verbosity=2,
    interactive=True,
    using=DEFAULT_DB_ALIAS,
    apps=global_apps,
    **kwargs,
):
    """
    Create content types for models in the given app.
    """
    if not app_config.models_module:
        return

    try:
        app_config = apps.get_app_config(app_config.label)
        ContentType = apps.get_model("contenttypes", "ContentType")
    except LookupError:
        return

    if not router.allow_migrate_model(using, ContentType):
        return

    all_model_names = {model._meta.model_name for model in app_config.get_models()}

    if not all_model_names:
        return

    ContentType.objects.clear_cache()

    existing_model_names = set(
        ContentType.objects.using(using)
        .filter(app_label=app_config.label)
        .values_list("model", flat=True)
    )

    cts = [
        ContentType(app_label=app_config.label, model=model_name)
        for model_name in sorted(all_model_names - existing_model_names)
    ]
    ContentType.objects.using(using).bulk_create(cts)
    if verbosity >= 2:
        for ct in cts:
            print(f"Adding content type '{ct.app_label} | {ct.model}'")
