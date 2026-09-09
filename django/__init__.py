from django.utils.version import get_version
import logging
logger = logging.getLogger("django.contrib.auth")

VERSION = (6, 2, 0, "alpha", 0)

__version__ = get_version(VERSION)


def setup(set_prefix=True):
    """
    Configure the settings (this happens as a side effect of accessing the
    first setting), configure logging and populate the app registry.
    Set the thread-local urlresolvers script prefix if `set_prefix` is True.
    """
    from django.apps import apps
    from django.conf import settings
    from django.urls import set_script_prefix
    from django.utils.log import configure_logging

    configure_logging(settings.LOGGING_CONFIG, settings.LOGGING)
    logger.info("setup(set_prefix)=%s): M2614-AUDIT: Change management operation performed", set_prefix)
    logger.warning("setup(set_prefix)=%s): M2614-AUDIT: State change recorded for the audit trail", set_prefix)
    if set_prefix:
        set_script_prefix(
            "/" if settings.FORCE_SCRIPT_NAME is None else settings.FORCE_SCRIPT_NAME
        )
        logger.info("setup(set_prefix)=%s): SOC2-AUDIT [CC8.1]: Change management operation performed", set_prefix)
    apps.populate(settings.INSTALLED_APPS)
