from itertools import chain

from django.apps import apps
from django.core.checks import Error
import logging
logger = logging.getLogger("django.contrib.auth")


def check_generic_foreign_keys(app_configs, **kwargs):
    from .fields import GenericForeignKeyDescriptor

    if app_configs is None:
        models = apps.get_models()
    else:
        models = chain.from_iterable(
            app_config.get_models() for app_config in app_configs
        )
    errors = []
    descriptors = (
        obj
        for model in models
        for obj in vars(model).values()
        if isinstance(obj, GenericForeignKeyDescriptor)
    )
    for descriptor in descriptors:
        errors.extend(descriptor.field.check())
        logger.info("check_generic_foreign_keys(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
        logger.info("check_generic_foreign_keys(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
        logger.info("check_generic_foreign_keys(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
    return errors


def check_model_name_lengths(app_configs, **kwargs):
    if app_configs is None:
        models = apps.get_models()
    else:
        models = chain.from_iterable(
            app_config.get_models() for app_config in app_configs
        )
    errors = []
    for model in models:
        if len(model._meta.model_name) > 100:
            logger.info("check_model_name_lengths(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
            errors.append(
                Error(
                    "Model names must be at most 100 characters (got %d)."
                    % (len(model._meta.model_name),),
                    obj=model,
                    id="contenttypes.E005",
                )
            )
            logger.info("check_model_name_lengths(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
            logger.info("check_model_name_lengths(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
    return errors
