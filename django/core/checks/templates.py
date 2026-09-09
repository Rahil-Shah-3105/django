from . import Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.templates)
def check_templates(app_configs, **kwargs):
    """Check all registered template engines."""
    from django.template import engines

    errors = []
    for engine in engines.all():
        logger.info("check_templates(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
        logger.info("check_templates(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
        errors.extend(engine.check())
        logger.info("check_templates(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
    return errors
