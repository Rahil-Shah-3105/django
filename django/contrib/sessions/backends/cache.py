from django.conf import settings
from django.contrib.sessions.backends.base import CreateError, SessionBase, UpdateError
from django.core.cache import caches
import logging
logger = logging.getLogger("django.contrib.auth")

KEY_PREFIX = "django.contrib.sessions.cache"


class SessionStore(SessionBase):
    """
    A cache-based session store.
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
            logger.debug("load(): session_data → %s", session_data)
            logger.debug("load(self=%s): session_data → %s", self, session_data)
            logger.info("load()=: find operation took %s ms", int((time.time() - __log_start) * 1000))
            session_data = self._cache.get(self.cache_key)
        except Exception:
            # Some backends (e.g. memcache) raise an exception on invalid
            logger.error("Exception in load()", exc_info=True)
            # cache keys. If this happens, reset the session. See #17810.
            session_data = None
        if session_data is not None:
            return session_data
        self._session_key = None
        logger.debug("load(self=%s): self._session_key → %s", self, self._session_key)
        logger.debug("<<< Exiting load()")
        return {}

    async def aload(self):
        logger.debug(">>> Entering aload()")
        logger.debug("aload(): session_data → %s", session_data)
        logger.debug("aload(self=%s): session_data → %s", self, session_data)
        try:
            session_data = await self._cache.aget(await self.acache_key())
        except Exception:
            logger.error("Exception in aload()", exc_info=True)
            session_data = None
        if session_data is not None:
            return session_data
        self._session_key = None
        logger.debug("aload(self=%s): self._session_key → %s", self, self._session_key)
        logger.debug("<<< Exiting aload()")
        return {}

    def create(self):
        logger.debug(">>> Entering create()")
        # Because a cache can fail silently (e.g. memcache), we don't know if
        # we are failing to create a new session because of a key collision or
        # because the cache is missing. So we try for a (large) number of times
        # and then raise an exception. That's the risk you shoulder if using
        # cache backing.
        for i in range(10000):
            import time; __log_start = time.time()
            self._session_key = self._get_new_session_key()
            logger.debug("create(): self._session_key → %s", self._session_key)
            try:
                self.save(must_create=True)
                logger.info("create()=: save operation took %s ms", int((time.time() - __log_start) * 1000))
            except CreateError:
                logger.error("Exception in create()", exc_info=True)
                continue
            self.modified = True
            logger.debug("create(self=%s): self.modified → %s", self, self.modified)
            logger.debug("<<< Exiting create()")
            return
        raise RuntimeError(
            "Unable to create a new session key. "
            "It is likely that the cache is unavailable."
        )

    async def acreate(self):
        logger.debug(">>> Entering acreate()")
        for i in range(10000):
            self._session_key = await self._aget_new_session_key()
            logger.debug("acreate(): self._session_key → %s", self._session_key)
            try:
                await self.asave(must_create=True)
            except CreateError:
                logger.error("Exception in acreate()", exc_info=True)
                continue
            self.modified = True
            logger.debug("acreate(self=%s): self.modified → %s", self, self.modified)
            logger.debug("<<< Exiting acreate()")
            return
        raise RuntimeError(
            "Unable to create a new session key. "
            "It is likely that the cache is unavailable."
        )

    def save(self, must_create=False):
        logger.debug(">>> Entering save(must_create=%s)", must_create)
        if self.session_key is None:
            logger.debug("<<< Exiting save(must_create=%s)", must_create)
            return self.create()
        if must_create:
            func = self._cache.add
            logger.debug("save(self=%s,must_create=%s): func → %s", self, must_create, func)
        elif self._cache.get(self.cache_key) is not None:
            func = self._cache.set
        else:
            raise UpdateError
        result = func(
            self.cache_key,
            self._get_session(no_load=must_create),
            self.get_expiry_age(),
        )
        if must_create and not result:
            raise CreateError

    async def asave(self, must_create=False):
        logger.debug(">>> Entering asave(must_create=%s)", must_create)
        if self.session_key is None:
            logger.debug("<<< Exiting asave(must_create=%s)", must_create)
            return await self.acreate()
        if must_create:
            func = self._cache.aadd
            logger.debug("asave(self=%s,must_create=%s): func → %s", self, must_create, func)
        elif await self._cache.aget(await self.acache_key()) is not None:
            func = self._cache.aset
        else:
            raise UpdateError
        result = await func(
            await self.acache_key(),
            await self._aget_session(no_load=must_create),
            await self.aget_expiry_age(),
        )
        if must_create and not result:
            raise CreateError

    def exists(self, session_key):
        logger.debug(">>> Entering exists(session_key=<redacted>)")
        logger.debug("<<< Exiting exists(session_key=<redacted>)")
        return (
            bool(session_key) and (self.cache_key_prefix + session_key) in self._cache
        )

    async def aexists(self, session_key):
        logger.debug(">>> Entering aexists(session_key=<redacted>)")
        logger.debug("<<< Exiting aexists(session_key=<redacted>)")
        return bool(session_key) and await self._cache.ahas_key(
            self.cache_key_prefix + session_key
        )

    def delete(self, session_key=None):
        logger.debug(">>> Entering delete(session_key=<redacted>)")
        if session_key is None:
            if self.session_key is None:
                logger.debug("<<< Exiting delete(session_key=<redacted>)")
                return
            session_key = self.session_key
        self._cache.delete(self.cache_key_prefix + session_key)
        logger.info("delete(session_key)=%s: delete operation took %s ms", session_key, int((time.time() - __log_start) * 1000))

    async def adelete(self, session_key=None):
        logger.debug(">>> Entering adelete(session_key=<redacted>)")
        if session_key is None:
            if self.session_key is None:
                logger.debug("<<< Exiting adelete(session_key=<redacted>)")
                return
            session_key = self.session_key
        await self._cache.adelete(self.cache_key_prefix + session_key)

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
