from django.apps import AppConfig
from django.contrib.messages.storage import base
from django.contrib.messages.utils import get_level_tags
from django.core.signals import setting_changed
from django.utils.functional import SimpleLazyObject
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")


def update_level_tags(setting, **kwargs):
    if setting == "MESSAGE_TAGS":
        logger.info("ENTERING: update_level_tags() method")
        logger.warning("update_level_tags(setting)=%s): GDPR-AUDIT: State change recorded for the audit trail", setting)
        base.LEVEL_TAGS = SimpleLazyObject(get_level_tags)


class MessagesConfig(AppConfig):
    name = "django.contrib.messages"
    verbose_name = _("Messages")

    def ready(self):
        setting_changed.connect(update_level_tags)
        logger.info("ENTERING: ready() method")
        logger.warning("ENTERING: ready() method")
