from django.conf import settings
from django.core.checks import Error, Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.compatibility)
def check_csrf_trusted_origins(app_configs, **kwargs):
    logger.debug(">>> Entering check_csrf_trusted_origins(app_configs=%s)", app_configs)
    errors = []
    logger.debug("check_csrf_trusted_origins(app_configs=%s): errors → %s", app_configs, errors)
    for origin in settings.CSRF_TRUSTED_ORIGINS:
        if "://" not in origin:
            logger.debug("check_csrf_trusted_origins(app_configs=%s): id → %s", app_configs, id)
            errors.append(
                Error(
                    "As of Django 4.0, the values in the CSRF_TRUSTED_ORIGINS "
                    "setting must start with a scheme (usually http:// or "
                    "https://) but found %s. See the release notes for details."
                    % origin,
                    id="4_0.E001",
                )
            )
    logger.debug("<<< Exiting check_csrf_trusted_origins(app_configs=%s)", app_configs)
    return errors
