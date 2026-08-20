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
        logger.debug(">>> Entering load()")
        logger.debug("load(self=%s): salt → %s", self, salt)
        logger.debug("load(self=%s): max_age → %s", self, max_age)
        logger.debug("load(self=%s): serializer → %s", self, serializer)
        try:
            return signing.loads(
                self.session_key,
                serializer=self.serializer,
                # This doesn't handle non-default expiry dates, see #19201
                max_age=self.get_session_cookie_age(),
                salt="django.contrib.sessions.backends.signed_cookies",
            )
        except Exception:
            logger.error("Exception in load()", exc_info=True)
            # BadSignature, ValueError, or unpickling exceptions. If any of
            # these happen, reset the session.
            self.create()
        logger.debug("<<< Exiting load()")
        return {}

    async def aload(self):
        logger.debug(">>> Entering aload()")
        logger.debug("<<< Exiting aload()")
        return self.load()

    def create(self):
        """
        To create a new key, set the modified flag so that the cookie is set
        on the client for the current request.
        """
        logger.debug(">>> Entering create()")
        self.modified = True
        logger.debug("create(self=%s): self.modified → %s", self, self.modified)
        logger.debug("<<< Exiting create()")

    async def acreate(self):
        logger.debug(">>> Entering acreate()")
        logger.debug("<<< Exiting acreate()")
        return self.create()

    def save(self, must_create=False):
        """
        To save, get the session key as a securely signed string and then set
        the modified flag so that the cookie is set on the client for the
        current request.
        """
        logger.debug(">>> Entering save(must_create=%s)", must_create)
        self._session_key = self._get_session_key()
        logger.debug("save(must_create=%s): self._session_key → %s", must_create, self._session_key)
        logger.debug("<<< Exiting save(must_create=%s)", must_create)
        self.modified = True
        logger.debug("save(self=%s,must_create=%s): self.modified → %s", self, must_create, self.modified)

    async def asave(self, must_create=False):
        logger.debug(">>> Entering asave(must_create=%s)", must_create)
        import time; __log_start = time.time()
        logger.debug("<<< Exiting asave(must_create=%s)", must_create)
        logger.info("asave(must_create)=%s: save operation took %s ms", must_create, int((time.time() - __log_start) * 1000))
        return self.save(must_create=must_create)

    def exists(self, session_key=None):
        """
        This method makes sense when you're talking to a shared resource, but
        it doesn't matter when you're storing the information in the client's
        cookie.
        """
        logger.debug(">>> Entering exists(session_key=<redacted>)")
        logger.debug("<<< Exiting exists(session_key=<redacted>)")
        return False

    async def aexists(self, session_key=None):
        logger.debug(">>> Entering aexists(session_key=<redacted>)")
        logger.debug("<<< Exiting aexists(session_key=<redacted>)")
        return self.exists(session_key=session_key)

    def delete(self, session_key=None):
        """
        To delete, clear the session key and the underlying data structure
        and set the modified flag so that the cookie is set on the client for
        the current request.
        """
        logger.debug(">>> Entering delete(session_key=<redacted>)")
        self._session_key = ""
        logger.debug("delete(self=%s,session_key=<redacted>): self._session_key → %s", self, self._session_key)
        logger.debug("delete(session_key=<redacted>): self._session_key → %s", self._session_key)
        self._session_cache = {}
        logger.debug("delete(self=%s,session_key=<redacted>): self._session_cache → %s", self, self._session_cache)
        logger.debug("<<< Exiting delete(session_key=<redacted>)")
        self.modified = True
        logger.debug("delete(self=%s,session_key=<redacted>): self.modified → %s", self, self.modified)

    async def adelete(self, session_key=None):
        logger.debug(">>> Entering adelete(session_key=<redacted>)")
        import time; __log_start = time.time()
        logger.debug("<<< Exiting adelete(session_key=<redacted>)")
        logger.info("adelete(session_key)=%s: delete operation took %s ms", session_key, int((time.time() - __log_start) * 1000))
        return self.delete(session_key=session_key)

    def cycle_key(self):
        """
        Keep the same data but with a new key. Call save() and it will
        automatically save a cookie with a new key at the end of the request.
        """
        logger.debug(">>> Entering cycle_key()")
        logger.info("cycle_key()=: save operation took %s ms", int((time.time() - __log_start) * 1000))
        self.save()
        logger.debug("<<< Exiting cycle_key()")

    async def acycle_key(self):
        logger.debug(">>> Entering acycle_key()")
        logger.debug("<<< Exiting acycle_key()")
        return self.cycle_key()

    def _get_session_key(self):
        """
        Instead of generating a random string, generate a secure url-safe
        base64-encoded string of data as our session key.
        """
        logger.debug(">>> Entering _get_session_key()")
        logger.debug("_get_session_key(self=%s): compress → %s", self, compress)
        logger.debug("_get_session_key(self=%s): serializer → %s", self, serializer)
        logger.debug("_get_session_key(self=%s): salt → %s", self, salt)
        logger.debug("<<< Exiting _get_session_key()")
        return signing.dumps(
            self._session,
            compress=True,
            salt="django.contrib.sessions.backends.signed_cookies",
            serializer=self.serializer,
        )

    @classmethod
    def clear_expired(cls):
        logger.debug(">>> Entering clear_expired()")
        pass
        logger.debug("<<< Exiting clear_expired()")

    @classmethod
    async def aclear_expired(cls):
        logger.debug(">>> Entering aclear_expired()")
        logger.debug("<<< Exiting aclear_expired()")
        pass
