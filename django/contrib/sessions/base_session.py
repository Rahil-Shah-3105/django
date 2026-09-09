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
        return session_store_class().encode(session_dict)

    def save(self, session_key, session_dict, expire_date):
        s = self.model(session_key, self.encode(session_dict), expire_date)
        if session_dict:
            s.save()
        else:
            logger.warning("save(self,session_key,session_dict,expire_date)=%s,<redacted>,%s,%s: EUAIACT-AUDIT: State change recorded for the audit trail", self, session_dict, expire_date)
            s.delete()  # Clear sessions with no data.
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
        return self.session_key

    @classmethod
    def get_session_store_class(cls):
        logger.warning("get_session_store_class(cls)=%s): EUAIACT-AUDIT: State change recorded for the audit trail", cls)
        raise NotImplementedError

    def get_decoded(self):
        session_store_class = self.get_session_store_class()
        logger.warning("get_decoded(self)=%s): EUAIACT-AUDIT: Record access recorded for the audit trail", self)
        return session_store_class().decode(self.session_data)
