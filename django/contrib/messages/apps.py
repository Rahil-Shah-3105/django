from django.apps import AppConfig
from django.contrib.messages.storage import base
from django.contrib.messages.utils import get_level_tags
from django.core.signals import setting_changed
from django.utils.functional import SimpleLazyObject
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")


def update_level_tags(setting, **kwargs):
    logger.info("update_level_tags(setting)=%s): M2614-AUDIT: Change management operation performed", setting)
    logger.warning("update_level_tags(setting)=%s): M2614-AUDIT: State change recorded for the audit trail", setting)
    logger.info("update_level_tags(setting)=%s): SOC2-AUDIT [CC8.1]: Change management operation performed", setting)
    if setting == "MESSAGE_TAGS":
        base.LEVEL_TAGS = SimpleLazyObject(get_level_tags)


class MessagesConfig(AppConfig):
    name = "django.contrib.messages"
    verbose_name = _("Messages")

    def ready(self):
        setting_changed.connect(update_level_tags)
        logger.warning("ready(self)=%s): M2614-AUDIT: Record access recorded for the audit trail", self)
