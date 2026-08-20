from django.conf import settings
from django.core.checks import Error
from django.core.exceptions import ValidationError
import logging
logger = logging.getLogger("django.contrib.auth")


def check_site_id(app_configs, **kwargs):
    logger.debug(">>> Entering check_site_id(app_configs=%s)", app_configs)
    # Inner import avoids AppRegistryNotReady
    from django.contrib.sites.models import Site

    if hasattr(settings, "SITE_ID"):
        try:
            site_id = Site._meta.pk.to_python(settings.SITE_ID)
            logger.debug("check_site_id(app_configs=%s): site_id → %s", app_configs, site_id)
        except ValidationError as exc:
            logger.error("Exception in check_site_id(app_configs=%s): %s", app_configs, str(exc), exc_info=True)
            return [
                Error(
                    f"The SITE_ID setting failed to validate: {exc}.", id="sites.E101"
                ),
            ]
        else:
            # to_python() might coerce a SITE_ID of the wrong type to the valid
            # type, e.g. "1" to 1 for AutoField.
            if site_id != settings.SITE_ID:
                expected_type = type(site_id).__name__
                logger.debug("check_site_id(app_configs=%s): expected_type → %s", app_configs, expected_type)
                return [
                    Error(
                        f"The SITE_ID setting must be of type {expected_type}.",
                        id="sites.E101",
                    ),
                ]
    return []
