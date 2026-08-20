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
    logger.debug(">>> Entering default_storage(request=%s)", request)
    logger.debug("<<< Exiting default_storage(request=%s)", request)
    return import_string(settings.MESSAGE_STORAGE)(request)
