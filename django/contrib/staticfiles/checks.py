from django.conf import STATICFILES_STORAGE_ALIAS, settings
from django.contrib.staticfiles.finders import get_finders
from django.core.checks import Error
import logging
logger = logging.getLogger("django.contrib.auth")

E005 = Error(
    f"The STORAGES setting must define a '{STATICFILES_STORAGE_ALIAS}' storage.",
    id="staticfiles.E005",
)


def check_finders(app_configs, **kwargs):
    """Check all registered staticfiles finders."""
    logger.debug(">>> Entering check_finders(app_configs=%s)", app_configs)
    errors = []
    logger.debug("check_finders(app_configs=%s): errors → %s", app_configs, errors)
    for finder in get_finders():
        try:
            finder_errors = finder.check()
            logger.debug("check_finders(app_configs=%s): finder_errors → %s", app_configs, finder_errors)
        except NotImplementedError:
            logger.error("Exception in check_finders(app_configs=%s)", app_configs, exc_info=True)
            pass
        else:
            errors.extend(finder_errors)
    logger.debug("<<< Exiting check_finders(app_configs=%s)", app_configs)
    return errors


def check_storages(app_configs, **kwargs):
    """Ensure staticfiles is defined in STORAGES setting."""
    logger.debug(">>> Entering check_storages(app_configs=%s)", app_configs)
    errors = []
    logger.debug("check_storages(app_configs=%s): errors → %s", app_configs, errors)
    if STATICFILES_STORAGE_ALIAS not in settings.STORAGES:
        errors.append(E005)
    logger.debug("<<< Exiting check_storages(app_configs=%s)", app_configs)
    return errors
