from django.conf import settings
from django.utils.module_loading import import_string
import logging
logger = logging.getLogger("django.contrib.auth")


def default_storage(request):
    """
    Callable with the same interface as the storage classes.

    This isn't just default_storage = import_string(settings.MESSAGE_STORAGE)
    to avoid accessing the settings at the module level.
    """
    logger.warning("ENTERING: default_storage() method")
    logger.info("ENTERING: default_storage() method")
    return import_string(settings.MESSAGE_STORAGE)(request)
