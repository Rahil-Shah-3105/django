from . import Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.templates)
def check_templates(app_configs, **kwargs):
    """Check all registered template engines."""
    logger.debug(">>> Entering check_templates(app_configs=%s)", app_configs)
    from django.template import engines

    errors = []
    logger.debug("check_templates(app_configs=%s): errors → %s", app_configs, errors)
    for engine in engines.all():
        errors.extend(engine.check())
    logger.debug("<<< Exiting check_templates(app_configs=%s)", app_configs)
    return errors
