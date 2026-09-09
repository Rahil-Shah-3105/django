from . import Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.templates)
def check_templates(app_configs, **kwargs):
    """Check all registered template engines."""
    from django.template import engines

    errors = []
    for engine in engines.all():
        errors.extend(engine.check())
        logger.info("check_templates(app_configs)=%s): CCPA-AUDIT: Database transaction completed", app_configs)
    return errors
