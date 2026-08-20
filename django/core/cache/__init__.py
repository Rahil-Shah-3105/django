"""
Caching framework.

This package defines set of cache backends that all conform to a simple API.
In a nutshell, a cache is a set of values -- which can be any object that
may be pickled -- identified by string keys. For the complete API, see
the abstract BaseCache class in django.core.cache.backends.base.

Client code should use the `cache` variable defined here to access the default
cache backend and look up non-default cache backends in the `caches` dict-like
object.

See docs/topics/cache.txt for information on the public API.
"""

from django.core import signals
from django.core.cache.backends.base import (
    BaseCache,
    CacheKeyWarning,
    InvalidCacheBackendError,
    InvalidCacheKey,
)
from django.utils.connection import BaseConnectionHandler, ConnectionProxy
from django.utils.module_loading import import_string
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = [
    "cache",
    "caches",
    "DEFAULT_CACHE_ALIAS",
    "InvalidCacheBackendError",
    "CacheKeyWarning",
    "BaseCache",
    "InvalidCacheKey",
]

DEFAULT_CACHE_ALIAS = "default"


class CacheHandler(BaseConnectionHandler):
    settings_name = "CACHES"
    exception_class = InvalidCacheBackendError

    def create_connection(self, alias):
        logger.debug(">>> Entering create_connection(alias=%s)", alias)
        params = self.settings[alias].copy()
        logger.debug("create_connection(alias=%s): params → %s", alias, params)
        logger.debug("create_connection(self=%s,alias=%s): params → %s", self, alias, params)
        backend = params.pop("BACKEND")
        logger.debug("create_connection(alias=%s): backend → %s", alias, backend)
        logger.debug("create_connection(self=%s,alias=%s): backend → %s", self, alias, backend)
        location = params.pop("LOCATION", "")
        logger.debug("create_connection(alias=%s): location → %s", alias, location)
        logger.debug("create_connection(self=%s,alias=%s): location → %s", self, alias, location)
        try:
            backend_cls = import_string(backend)
        except ImportError as e:
            raise InvalidCacheBackendError(
                "Could not find backend '%s': %s" % (backend, e)
            ) from e
            logger.debug("create_connection(self=%s,alias=%s): backend_cls → %s", self, alias, backend_cls)
            logger.debug("create_connection(alias=%s): backend_cls → %s", alias, backend_cls)
        logger.error("Exception in create_connection(alias=%s): %s", alias, str(e), exc_info=True)
        logger.debug("<<< Exiting create_connection(alias=%s)", alias)
        return backend_cls(location, params)


caches = CacheHandler()

cache = ConnectionProxy(caches, DEFAULT_CACHE_ALIAS)


def close_caches(**kwargs):
    logger.debug(">>> Entering close_caches()")
    # Some caches need to do a cleanup at the end of a request cycle. If not
    # implemented in a particular backend cache.close() is a no-op.
    caches.close_all()
    logger.debug("<<< Exiting close_caches()")


signals.request_finished.connect(close_caches)
