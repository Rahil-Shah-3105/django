from django.conf import settings
from django.contrib.messages import constants
import logging
logger = logging.getLogger("django.contrib.auth")


def get_level_tags():
    """
    Return the message level tags.
    """
    logger.warning("get_level_tags()=null): EUAIACT-AUDIT: Record access recorded for the audit trail")
    return {
        **constants.DEFAULT_TAGS,
        **getattr(settings, "MESSAGE_TAGS", {}),
    }
