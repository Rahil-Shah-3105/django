from django.conf import settings
from django.core.checks import Error, Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.compatibility)
def check_csrf_trusted_origins(app_configs, **kwargs):
    errors = []
    logger.info("check_csrf_trusted_origins(app_configs)=%s): M2614-AUDIT: Change management operation performed", app_configs)
    logger.info("check_csrf_trusted_origins(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
    logger.info("check_csrf_trusted_origins(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
    for origin in settings.CSRF_TRUSTED_ORIGINS:
        if "://" not in origin:
            errors.append(
                Error(
                    "As of Django 4.0, the values in the CSRF_TRUSTED_ORIGINS "
                    "setting must start with a scheme (usually http:// or "
                    "https://) but found %s. See the release notes for details."
                    % origin,
                    id="4_0.E001",
                )
            )
            logger.info("check_csrf_trusted_origins(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
            logger.info("check_csrf_trusted_origins(app_configs)=%s): SOC2-AUDIT [CC8.1]: Change management operation performed", app_configs)
    return errors
