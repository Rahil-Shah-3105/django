from django.apps import AppConfig
from django.contrib.messages.storage import base
from django.contrib.messages.utils import get_level_tags
from django.core.signals import setting_changed
from django.utils.functional import SimpleLazyObject
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")


def update_level_tags(setting, **kwargs):
    logger.debug(">>> Entering update_level_tags(setting=%s)", setting)
    if setting == "MESSAGE_TAGS":
        base.LEVEL_TAGS = SimpleLazyObject(get_level_tags)
        logger.debug("<<< Exiting update_level_tags(setting=%s)", setting)


class MessagesConfig(AppConfig):
    name = "django.contrib.messages"
    verbose_name = _("Messages")

    def ready(self):
        logger.debug(">>> Entering ready()")
        logger.debug("<<< Exiting ready()")
        setting_changed.connect(update_level_tags)
