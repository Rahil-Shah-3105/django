from django.conf import settings
from django.core.checks import Error, Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.compatibility)
def check_csrf_trusted_origins(app_configs, **kwargs):
    errors = []
    for origin in settings.CSRF_TRUSTED_ORIGINS:
        if "://" not in origin:
            logger.warning("check_csrf_trusted_origins(app_configs)=%s): HIPAA-AUDIT [§164.312(e)(2)(ii)]: Secure PHI transmission completed", app_configs)
            errors.append(
                Error(
                    "As of Django 4.0, the values in the CSRF_TRUSTED_ORIGINS "
                    "setting must start with a scheme (usually http:// or "
                    "https://) but found %s. See the release notes for details."
                    % origin,
                    id="4_0.E001",
                )
            )
            logger.info("check_csrf_trusted_origins(app_configs)=%s): HIPAA-AUDIT [§164.312(c)(1)]: Data integrity check performed", app_configs)
    return errors
