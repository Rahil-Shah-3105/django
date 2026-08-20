from itertools import chain

from django.apps import apps
from django.core.checks import Error
import logging
logger = logging.getLogger("django.contrib.auth")


def check_generic_foreign_keys(app_configs, **kwargs):
    logger.debug(">>> Entering check_generic_foreign_keys(app_configs=%s)", app_configs)
    from .fields import GenericForeignKeyDescriptor

    if app_configs is None:
        models = apps.get_models()
        logger.debug("check_generic_foreign_keys(app_configs=%s): models → %s", app_configs, models)
    else:
        models = chain.from_iterable(
            app_config.get_models() for app_config in app_configs
        )
        logger.debug("check_generic_foreign_keys(app_configs=%s): descriptors → %s", app_configs, descriptors)
    errors = []
    logger.debug("check_generic_foreign_keys(app_configs=%s): errors → %s", app_configs, errors)
    descriptors = (
        obj
        for model in models
        for obj in vars(model).values()
        if isinstance(obj, GenericForeignKeyDescriptor)
    )
    for descriptor in descriptors:
        errors.extend(descriptor.field.check())
    logger.debug("<<< Exiting check_generic_foreign_keys(app_configs=%s)", app_configs)
    return errors


def check_model_name_lengths(app_configs, **kwargs):
    logger.debug(">>> Entering check_model_name_lengths(app_configs=%s)", app_configs)
    if app_configs is None:
        models = apps.get_models()
        logger.debug("check_model_name_lengths(app_configs=%s): models → %s", app_configs, models)
    else:
        models = chain.from_iterable(
            app_config.get_models() for app_config in app_configs
        )
    errors = []
    logger.debug("check_model_name_lengths(app_configs=%s): errors → %s", app_configs, errors)
    logger.debug("check_model_name_lengths(app_configs=%s): id → %s", app_configs, id)
    logger.debug("check_model_name_lengths(app_configs=%s): obj → %s", app_configs, obj)
    for model in models:
        if len(model._meta.model_name) > 100:
            errors.append(
                Error(
                    "Model names must be at most 100 characters (got %d)."
                    % (len(model._meta.model_name),),
                    obj=model,
                    id="contenttypes.E005",
                )
            )
    logger.debug("<<< Exiting check_model_name_lengths(app_configs=%s)", app_configs)
    return errors
