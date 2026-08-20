from django.conf import settings
from django.contrib.messages import constants
import logging
logger = logging.getLogger("django.contrib.auth")


def get_level_tags():
    """
    Return the message level tags.
    """
    logger.debug(">>> Entering get_level_tags()")
    logger.debug("<<< Exiting get_level_tags()")
    return {
        **constants.DEFAULT_TAGS,
        **getattr(settings, "MESSAGE_TAGS", {}),
    }
