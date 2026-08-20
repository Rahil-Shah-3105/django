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
        logger.debug(">>> Entering encode(session_dict=%s)", session_dict)
        session_store_class = self.model.get_session_store_class()
        logger.debug("encode(self=%s,session_dict=%s): session_store_class → %s", self, session_dict, session_store_class)
        logger.debug("encode(session_dict=%s): session_store_class → %s", session_dict, session_store_class)
        logger.debug("<<< Exiting encode(session_dict=%s)", session_dict)
        return session_store_class().encode(session_dict)

    def save(self, session_key, session_dict, expire_date):
        logger.debug(">>> Entering save(session_key=<redacted>,session_dict=%s,expire_date=%s)", session_dict, expire_date)
        import time; __log_start = time.time()
        s = self.model(session_key, self.encode(session_dict), expire_date)
        if session_dict:
            logger.debug("save(session_key=<redacted>,session_dict=%s,expire_date=%s): s → %s", session_dict, expire_date, s)
            s.save()
        else:
            logger.info("save(session_key,session_dict,expire_date)=%s,%s,%s: save operation took %s ms", session_key, session_dict, expire_date, int((time.time() - __log_start) * 1000))
            logger.info("save(session_key,session_dict,expire_date)=%s,%s,%s: delete operation took %s ms", session_key, session_dict, expire_date, int((time.time() - __log_start) * 1000))
            s.delete()  # Clear sessions with no data.
        logger.debug("<<< Exiting save(session_key=<redacted>,session_dict=%s,expire_date=%s)", session_dict, expire_date)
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
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.session_key

    @classmethod
    def get_session_store_class(cls):
        logger.debug(">>> Entering get_session_store_class()")
        logger.debug("<<< Exiting get_session_store_class()")
        raise NotImplementedError

    def get_decoded(self):
        logger.debug(">>> Entering get_decoded()")
        session_store_class = self.get_session_store_class()
        logger.debug("get_decoded(self=%s): session_store_class → %s", self, session_store_class)
        logger.debug("<<< Exiting get_decoded()")
        logger.debug("get_decoded(): session_store_class → %s", session_store_class)
        return session_store_class().decode(self.session_data)
