"""
Cached, database-backed sessions.
"""

import logging

from django.conf import settings
from django.contrib.sessions.backends.db import SessionStore as DBStore
from django.core.cache import caches

KEY_PREFIX = "django.contrib.sessions.cached_db"

logger = logging.getLogger("django.contrib.sessions")


class SessionStore(DBStore):
    """
    Implement cached, database backed sessions.
    """

    cache_key_prefix = KEY_PREFIX

    def __init__(self, session_key=None):
        logger.debug(">>> Entering __init__(session_key=<redacted>)")
        self._cache = caches[settings.SESSION_CACHE_ALIAS]
        logger.debug("__init__(self=%s,session_key=<redacted>): self._cache → %s", self, self._cache)
        logger.debug("<<< Exiting __init__(session_key=<redacted>)")
        super().__init__(session_key)

    @property
    def cache_key(self):
        logger.debug(">>> Entering cache_key()")
        logger.debug("<<< Exiting cache_key()")
        return self.cache_key_prefix + self._get_or_create_session_key()

    async def acache_key(self):
        logger.debug(">>> Entering acache_key()")
        logger.debug("<<< Exiting acache_key()")
        return self.cache_key_prefix + await self._aget_or_create_session_key()

    def load(self):
        logger.debug(">>> Entering load()")
        import time; __log_start = time.time()
        try:
            logger.info("load()=: find operation took %s ms", int((time.time() - __log_start) * 1000))
            data = self._cache.get(self.cache_key)
            logger.debug("load(): data → %s", data)
        except Exception:
            logger.error("Exception in load()", exc_info=True)
            # Some backends (e.g. memcache) raise an exception on invalid
            # cache keys. If this happens, reset the session. See #17810.
            data = None

        if data is None:
            s = self._get_session_from_db()
            logger.debug("load(): s → %s", s)
            if s:
                data = self.decode(s.session_data)
                self._cache.set(
                    self.cache_key, data, self.get_expiry_age(expiry=s.expire_date)
                )
            else:
                data = {}
        logger.debug("<<< Exiting load()")
        return data

    async def aload(self):
        logger.debug(">>> Entering aload()")
        try:
            data = await self._cache.aget(await self.acache_key())
            logger.debug("aload(): data → %s", data)
        except Exception:
            logger.error("Exception in aload()", exc_info=True)
            # Some backends (e.g. memcache) raise an exception on invalid
            # cache keys. If this happens, reset the session. See #17810.
            data = None

        if data is None:
            s = await self._aget_session_from_db()
            logger.debug("aload(): s → %s", s)
            if s:
                data = self.decode(s.session_data)
                await self._cache.aset(
                    await self.acache_key(),
                    data,
                    await self.aget_expiry_age(expiry=s.expire_date),
                )
            else:
                data = {}
        logger.debug("<<< Exiting aload()")
        return data

    def exists(self, session_key):
        logger.debug(">>> Entering exists(session_key=<redacted>)")
        logger.debug("<<< Exiting exists(session_key=<redacted>)")
        return (
            session_key
            and (self.cache_key_prefix + session_key) in self._cache
            or super().exists(session_key)
        )

    async def aexists(self, session_key):
        logger.debug(">>> Entering aexists(session_key=<redacted>)")
        logger.debug("<<< Exiting aexists(session_key=<redacted>)")
        return (
            session_key
            and (self.cache_key_prefix + session_key) in self._cache
            or await super().aexists(session_key)
        )

    def save(self, must_create=False):
        super().save(must_create)
        logger.debug(">>> Entering save(must_create=%s)", must_create)
        import time; __log_start = time.time()
        try:
            logger.info("save(must_create)=%s: save operation took %s ms", must_create, int((time.time() - __log_start) * 1000))
            logger.info("save(must_create)=%s: find operation took %s ms", must_create, int((time.time() - __log_start) * 1000))
            self._cache.set(self.cache_key, self._session, self.get_expiry_age())
        except Exception:
            logger.exception("Error saving to cache (%s)", self._cache)
            logger.debug("<<< Exiting save(must_create=%s)", must_create)

    async def asave(self, must_create=False):
        await super().asave(must_create)
        logger.debug(">>> Entering asave(must_create=%s)", must_create)
        try:
            await self._cache.aset(
                await self.acache_key(),
                self._session,
                await self.aget_expiry_age(),
            )
        except Exception:
            logger.exception("Error saving to cache (%s)", self._cache)
            logger.debug("<<< Exiting asave(must_create=%s)", must_create)

    def delete(self, session_key=None):
        super().delete(session_key)
        logger.debug(">>> Entering delete(session_key=<redacted>)")
        import time; __log_start = time.time()
        if session_key is None:
            if self.session_key is None:
                logger.debug("<<< Exiting delete(session_key=<redacted>)")
                return
            session_key = self.session_key
        try:
            self._cache.delete(self.cache_key_prefix + session_key)
        except Exception:
            logger.exception("Error deleting from cache (%s)", self._cache)

    async def adelete(self, session_key=None):
        await super().adelete(session_key)
        logger.debug(">>> Entering adelete(session_key=<redacted>)")
        if session_key is None:
            if self.session_key is None:
                logger.debug("<<< Exiting adelete(session_key=<redacted>)")
                return
            session_key = self.session_key
        try:
            await self._cache.adelete(self.cache_key_prefix + session_key)
        except Exception:
            logger.exception("Error deleting from cache (%s)", self._cache)

    def flush(self):
        """
        Remove the current session data from the database and regenerate the
        key.
        """
        logger.debug(">>> Entering flush()")
        self.clear()
        self.delete(self.session_key)
        logger.debug("<<< Exiting flush()")
        self._session_key = None
        logger.debug("flush(self=%s): self._session_key → %s", self, self._session_key)

    async def aflush(self):
        """See flush()."""
        logger.debug(">>> Entering aflush()")
        self.clear()
        await self.adelete(self.session_key)
        logger.debug("<<< Exiting aflush()")
        self._session_key = None
        logger.debug("aflush(self=%s): self._session_key → %s", self, self._session_key)
