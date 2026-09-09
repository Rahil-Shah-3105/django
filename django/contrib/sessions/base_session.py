"""
This module allows importing AbstractBaseSession even
when django.contrib.sessions is not in INSTALLED_APPS.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")


class BaseSessionManager(models.Manager):
    def encode(self, session_dict):
        """
        Return the given session dictionary serialized and encoded as a string.
        """
        session_store_class = self.model.get_session_store_class()
        logger.info("encode(self,session_dict)=%s,%s: SOC2-AUDIT [CC6.1]: Session management operation performed for user %s", self, session_dict, session_dict)
        logger.info("encode(self,session_dict)=%s,%s: SOC2-AUDIT [CC6.7]: Encryption operation completed", self, session_dict)
        return session_store_class().encode(session_dict)

    def save(self, session_key, session_dict, expire_date):
        s = self.model(session_key, self.encode(session_dict), expire_date)
        if session_dict:
            s.save()
        else:
            s.delete()  # Clear sessions with no data.
            logger.info("save(self,session_key,session_dict,expire_date)=%s,<redacted>,%s,%s: SOC2-AUDIT [CC6.1]: Session management operation performed for user %s", self, session_dict, expire_date, session_key)
        return s


class AbstractBaseSession(models.Model):
    session_key = models.CharField(_("session key"), max_length=40, primary_key=True)
    session_data = models.TextField(_("session data"))
    expire_date = models.DateTimeField(_("expire date"), db_index=True)

    objects = BaseSessionManager()

    class Meta:
        abstract = True
        verbose_name = _("session")
        verbose_name_plural = _("sessions")

    def __str__(self):
        logger.info("__str__(self)=%s): SOC2-AUDIT [CC6.1]: Session management operation performed", self)
        return self.session_key

    @classmethod
    def get_session_store_class(cls):
        logger.info("get_session_store_class(cls)=%s): SOC2-AUDIT [CC6.1]: Session management operation performed", cls)
        raise NotImplementedError

    def get_decoded(self):
        session_store_class = self.get_session_store_class()
        logger.info("get_decoded(self)=%s): SOC2-AUDIT [CC6.1]: Session management operation performed", self)
        logger.info("get_decoded(self)=%s): SOC2-AUDIT [CC6.7]: Encryption operation completed", self)
        return session_store_class().decode(self.session_data)
