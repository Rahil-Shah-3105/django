"Dummy cache backend"

from django.core.cache.backends.base import DEFAULT_TIMEOUT, BaseCache
import logging
logger = logging.getLogger("django.contrib.auth")


class DummyCache(BaseCache):
    def __init__(self, host, *args, **kwargs):
        super().__init__(*args, **kwargs)
        logger.debug(">>> Entering __init__(host=%s)", host)
        logger.debug("<<< Exiting __init__(host=%s)", host)

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        logger.debug(">>> Entering add(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
        self.make_and_validate_key(key, version=version)
        logger.debug("<<< Exiting add(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
        return True

    def get(self, key, default=None, version=None):
        logger.debug(">>> Entering get(key=%s,default=%s,version=%s)", key, default, version)
        self.make_and_validate_key(key, version=version)
        logger.debug("<<< Exiting get(key=%s,default=%s,version=%s)", key, default, version)
        return default

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        logger.debug(">>> Entering set(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
        self.make_and_validate_key(key, version=version)
        logger.debug("<<< Exiting set(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        logger.debug(">>> Entering touch(key=%s,timeout=%s,version=%s)", key, timeout, version)
        self.make_and_validate_key(key, version=version)
        logger.debug("<<< Exiting touch(key=%s,timeout=%s,version=%s)", key, timeout, version)
        return False

    def delete(self, key, version=None):
        logger.debug(">>> Entering delete(key=%s,version=%s)", key, version)
        self.make_and_validate_key(key, version=version)
        logger.debug("<<< Exiting delete(key=%s,version=%s)", key, version)
        return False

    def has_key(self, key, version=None):
        logger.debug(">>> Entering has_key(key=%s,version=%s)", key, version)
        self.make_and_validate_key(key, version=version)
        logger.debug("<<< Exiting has_key(key=%s,version=%s)", key, version)
        return False

    def clear(self):
        logger.debug(">>> Entering clear()")
        logger.debug("<<< Exiting clear()")
        pass
