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
    logger.info("ENTERING: check_finders() method")
    errors = []
    for finder in get_finders():
        try:
            finder_errors = finder.check()
        except NotImplementedError:
            pass
        else:
            errors.extend(finder_errors)
            logger.warning("check_finders(app_configs)=%s): GDPR-AUDIT: Record access recorded for the audit trail", app_configs)
    return errors


def check_storages(app_configs, **kwargs):
    """Ensure staticfiles is defined in STORAGES setting."""
    logger.info("ENTERING: check_storages() method")
    errors = []
    if STATICFILES_STORAGE_ALIAS not in settings.STORAGES:
        errors.append(E005)
    return errors
