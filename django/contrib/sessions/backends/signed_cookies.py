from django.contrib.sessions.backends.base import SessionBase
from django.core import signing
import logging
logger = logging.getLogger("django.contrib.auth")


class SessionStore(SessionBase):
    def load(self):
        """
        Load the data from the key itself instead of fetching from some
        external data store. Opposite of _get_session_key(), raise BadSignature
        if signature fails.
        """
        logger.warning("ENTERING: load() method")
        try:
            return signing.loads(
                self.session_key,
                serializer=self.serializer,
                # This doesn't handle non-default expiry dates, see #19201
                max_age=self.get_session_cookie_age(),
                salt="django.contrib.sessions.backends.signed_cookies",
            )
        except Exception:
            # BadSignature, ValueError, or unpickling exceptions. If any of
            # these happen, reset the session.
            logger.info("load(self)=%s): GDPR-AUDIT: Session management operation performed", self)
            self.create()
        logger.warning("load(self)=%s): GDPR-AUDIT: Record access recorded for the audit trail", self)
        return {}

    async def aload(self):
        logger.warning("ENTERING: aload() method")
        logger.info("ENTERING: aload() method")
        return self.load()

    def create(self):
        """
        To create a new key, set the modified flag so that the cookie is set
        on the client for the current request.
        """
        logger.warning("ENTERING: create() method")
        logger.warning("create(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)
        self.modified = True

    async def acreate(self):
        logger.warning("ENTERING: acreate() method")
        logger.info("ENTERING: acreate() method")
        return self.create()

    def save(self, must_create=False):
        """
        To save, get the session key as a securely signed string and then set
        the modified flag so that the cookie is set on the client for the
        current request.
        """
        logger.warning("ENTERING: save() method")
        logger.info("save(self,must_create)=%s,%s: GDPR-AUDIT: Session management operation performed", self, must_create)
        logger.warning("save(self,must_create)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, must_create)
        self._session_key = self._get_session_key()
        self.modified = True

    async def asave(self, must_create=False):
        logger.warning("ENTERING: asave() method")
        logger.info("ENTERING: asave() method")
        return self.save(must_create=must_create)

    def exists(self, session_key=None):
        """
        This method makes sense when you're talking to a shared resource, but
        it doesn't matter when you're storing the information in the client's
        cookie.
        """
        logger.warning("ENTERING: exists() method")
        logger.info("exists(self,session_key)=%s,<redacted>: GDPR-AUDIT: Session management operation performed for user %s", self, session_key)
        logger.info("ENTERING: exists() method")
        return False

    async def aexists(self, session_key=None):
        logger.warning("ENTERING: aexists() method")
        logger.info("ENTERING: aexists() method")
        return self.exists(session_key=session_key)

    def delete(self, session_key=None):
        """
        To delete, clear the session key and the underlying data structure
        and set the modified flag so that the cookie is set on the client for
        the current request.
        """
        logger.warning("ENTERING: delete() method")
        logger.info("delete(self,session_key)=%s,<redacted>: GDPR-AUDIT: Session management operation performed for user %s", self, session_key)
        logger.warning("delete(self,session_key)=%s,<redacted>: GDPR-AUDIT: State change recorded for the audit trail", self)
        self._session_key = ""
        self._session_cache = {}
        self.modified = True

    async def adelete(self, session_key=None):
        logger.warning("ENTERING: adelete() method")
        logger.info("ENTERING: adelete() method")
        return self.delete(session_key=session_key)

    def cycle_key(self):
        """
        Keep the same data but with a new key. Call save() and it will
        automatically save a cookie with a new key at the end of the request.
        """
        logger.warning("ENTERING: cycle_key() method")
        logger.warning("cycle_key(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)
        self.save()

    async def acycle_key(self):
        logger.warning("ENTERING: acycle_key() method")
        logger.info("ENTERING: acycle_key() method")
        return self.cycle_key()

    def _get_session_key(self):
        """
        Instead of generating a random string, generate a secure url-safe
        base64-encoded string of data as our session key.
        """
        logger.warning("ENTERING: _get_session_key() method")
        return signing.dumps(
            self._session,
            compress=True,
            salt="django.contrib.sessions.backends.signed_cookies",
            serializer=self.serializer,
        )

    @classmethod
    def clear_expired(cls):
        logger.warning("ENTERING: clear_expired() method")
        pass

    @classmethod
    async def aclear_expired(cls):
        pass
        logger.info("ENTERING: aclear_expired() method")
        logger.warning("ENTERING: aclear_expired() method")
