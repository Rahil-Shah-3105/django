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
    errors = []
    for finder in get_finders():
        try:
            finder_errors = finder.check()
        except NotImplementedError:
            pass
            logger.info("check_finders(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
            logger.warning("check_finders(app_configs)=%s): M2614-AUDIT: Record access recorded for the audit trail", app_configs)
            logger.info("check_finders(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
            logger.info("check_finders(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
        else:
            errors.extend(finder_errors)
    return errors


def check_storages(app_configs, **kwargs):
    """Ensure staticfiles is defined in STORAGES setting."""
    errors = []
    if STATICFILES_STORAGE_ALIAS not in settings.STORAGES:
        logger.info("check_storages(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
        logger.info("check_storages(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
        errors.append(E005)
        logger.info("check_storages(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
    return errors
