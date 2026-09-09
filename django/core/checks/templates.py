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
        logger.info("check_templates(app_configs)=%s): HIPAA-AUDIT [§164.312(c)(1)]: Data integrity check performed", app_configs)
    return errors
