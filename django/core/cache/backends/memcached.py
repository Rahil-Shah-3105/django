"Memcached cache backend"

import re
import time

from django.core.cache.backends.base import (
    DEFAULT_TIMEOUT,
    BaseCache,
    InvalidCacheKey,
    memcache_key_warnings,
)
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class BaseMemcachedCache(BaseCache):
    def __init__(self, server, params, library, value_not_found_exception):
        super().__init__(params)
        logger.debug(">>> Entering __init__(server=%s,params=%s,library=%s,value_not_found_exception=%s)", server, params, library, value_not_found_exception)
        if isinstance(server, str):
            self._servers = re.split("[;,]", server)
        else:
            self._servers = server
            logger.debug("__init__(self=%s,server=%s,params=%s,library=%s,value_not_found_exception=%s): self._servers → %s", self, server, params, library, value_not_found_exception, self._servers)

        # Exception type raised by the underlying client library for a
        # nonexistent key.
        self.LibraryValueNotFoundException = value_not_found_exception
        logger.debug("__init__(self=%s,server=%s,params=%s,library=%s,value_not_found_exception=%s): self.LibraryValueNotFoundException → %s", self, server, params, library, value_not_found_exception, self.LibraryValueNotFoundException)

        logger.debug("<<< Exiting __init__(server=%s,params=%s,library=%s,value_not_found_exception=%s)", server, params, library, value_not_found_exception)
        self._lib = library
        logger.debug("__init__(self=%s,server=%s,params=%s,library=%s,value_not_found_exception=%s): self._lib → %s", self, server, params, library, value_not_found_exception, self._lib)
        self._class = library.Client
        logger.debug("__init__(self=%s,server=%s,params=%s,library=%s,value_not_found_exception=%s): self._class → %s", self, server, params, library, value_not_found_exception, self._class)
        self._options = params.get("OPTIONS") or {}
        logger.debug("__init__(server=%s,params=%s,library=%s,value_not_found_exception=%s): self._options → %s", server, params, library, value_not_found_exception, self._options)

    @property
    def client_servers(self):
        return self._servers

    logger.debug(">>> Entering client_servers()")
    logger.debug("client_servers(self=%s): output → %s", self, output)
    logger.debug("<<< Exiting client_servers()")
    @cached_property
    def _cache(self):
        """
        Implement transparent thread-safe access to a memcached client.
        """
        logger.debug(">>> Entering _cache()")
        logger.debug("<<< Exiting _cache()")
        return self._class(self.client_servers, **self._options)

    def get_backend_timeout(self, timeout=DEFAULT_TIMEOUT):
        """
        Memcached deals with long (> 30 days) timeouts in a special
        way. Call this function to obtain a safe value for your timeout.
        """
        logger.debug(">>> Entering get_backend_timeout(timeout=%s)", timeout)
        if timeout == DEFAULT_TIMEOUT:
            timeout = self.default_timeout

        if timeout is None:
            # Using 0 in memcache sets a non-expiring timeout.
            return 0
        elif int(timeout) == 0:
            # Other cache backends treat 0 as set-and-expire. To achieve this
            # in memcache backends, a negative timeout must be passed.
            timeout = -1

        if timeout > 2592000:  # 60*60*24*30, 30 days
            # See:
            # https://github.com/memcached/memcached/wiki/Programming#expiration
            # "Expiration times can be set from 0, meaning "never expire", to
            # 30 days. Any time higher than 30 days is interpreted as a Unix
            # timestamp date. If you want to expire an object on January 1st of
            # next year, this is how you do that."
            #
            # This means that we have to switch to absolute timestamps.
            timeout += int(time.time())
        logger.debug("<<< Exiting get_backend_timeout(timeout=%s)", timeout)
        return int(timeout)

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        logger.debug(">>> Entering add(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("add(key=%s,value=%s,timeout=%s,version=%s): key → %s", key, value, timeout, version, key)
        logger.debug("<<< Exiting add(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
        return self._cache.add(key, value, self.get_backend_timeout(timeout))

    def get(self, key, default=None, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.debug("get(key=%s,default=%s,version=%s): key → %s", key, default, version, key)
        logger.debug("<<< Exiting get(key=%s,default=%s,version=%s)", key, default, version)
        return self._cache.get(key, default)

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.debug("set(key=%s,value=%s,timeout=%s,version=%s): key → %s", key, value, timeout, version, key)
        if not self._cache.set(key, value, self.get_backend_timeout(timeout)):
            # Make sure the key doesn't keep its old value in case of failure
            # to set (memcached's 1MB limit).
            self._cache.delete(key)
            logger.debug("<<< Exiting set(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.debug(">>> Entering touch(key=%s,timeout=%s,version=%s)", key, timeout, version)
        logger.debug("touch(key=%s,timeout=%s,version=%s): key → %s", key, timeout, version, key)
        logger.debug("<<< Exiting touch(key=%s,timeout=%s,version=%s)", key, timeout, version)
        return bool(self._cache.touch(key, self.get_backend_timeout(timeout)))

    def delete(self, key, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.debug("delete(key=%s,version=%s): key → %s", key, version, key)
        logger.debug("<<< Exiting delete(key=%s,version=%s)", key, version)
        return bool(self._cache.delete(key))

    def get_many(self, keys, version=None):
        logger.debug(">>> Entering get_many(keys=%s,version=%s)", keys, version)
        key_map = {
            self.make_and_validate_key(key, version=version): key for key in keys
        }
        logger.debug("get_many(self=%s,keys=%s,version=%s): key_map → %s", self, keys, version, key_map)
        ret = self._cache.get_multi(key_map.keys())
        logger.debug("get_many(keys=%s,version=%s): ret → %s", keys, version, ret)
        logger.debug("get_many(self=%s,keys=%s,version=%s): ret → %s", self, keys, version, ret)
        logger.debug("<<< Exiting get_many(keys=%s,version=%s)", keys, version)
        return {key_map[k]: v for k, v in ret.items()}

    def close(self, **kwargs):
        # Many clients don't clean up connections properly.
        self._cache.disconnect_all()
        logger.debug(">>> Entering close()")
        logger.debug("<<< Exiting close()")

    def incr(self, key, delta=1, version=None):
        logger.debug(">>> Entering incr(key=%s,delta=%s,version=%s)", key, delta, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("incr(key=%s,delta=%s,version=%s): key → %s", key, delta, version, key)
        try:
            # Memcached doesn't support negative delta.
            if delta < 0:
                val = self._cache.decr(key, -delta)
                logger.debug("incr(self=%s,key=%s,delta=%s,version=%s): val → %s", self, key, delta, version, val)
            else:
                val = self._cache.incr(key, delta)
        # Normalize an exception raised by the underlying client library to
        # ValueError in the event of a nonexistent key when calling
        # incr()/decr().
        except self.LibraryValueNotFoundException:
            logger.error("Exception in incr(key=%s,delta=%s,version=%s)", key, delta, version, exc_info=True)
            val = None
        if val is None:
            raise ValueError("Key '%s' not found" % key)
        logger.debug("<<< Exiting incr(key=%s,delta=%s,version=%s)", key, delta, version)
        return val

    def set_many(self, data, timeout=DEFAULT_TIMEOUT, version=None):
        logger.debug(">>> Entering set_many(data=%s,timeout=%s,version=%s)", data, timeout, version)
        logger.debug("set_many(self=%s,data=%s,timeout=%s,version=%s): safe_key → %s", self, data, timeout, version, safe_key)
        logger.debug("set_many(data=%s,timeout=%s,version=%s): safe_key → %s", data, timeout, version, safe_key)
        logger.debug("set_many(self=%s,data=%s,timeout=%s,version=%s): failed_keys → %s", self, data, timeout, version, failed_keys)
        safe_data = {}
        logger.debug("set_many(data=%s,timeout=%s,version=%s): safe_data → %s", data, timeout, version, safe_data)
        logger.debug("set_many(self=%s,data=%s,timeout=%s,version=%s): safe_data → %s", self, data, timeout, version, safe_data)
        original_keys = {}
        logger.debug("set_many(self=%s,data=%s,timeout=%s,version=%s): original_keys → %s", self, data, timeout, version, original_keys)
        for key, value in data.items():
            safe_key = self.make_and_validate_key(key, version=version)
            safe_data[safe_key] = value
            original_keys[safe_key] = key
        failed_keys = self._cache.set_multi(
            safe_data, self.get_backend_timeout(timeout)
        )
        logger.debug("<<< Exiting set_many(data=%s,timeout=%s,version=%s)", data, timeout, version)
        return [original_keys[k] for k in failed_keys]

    def delete_many(self, keys, version=None):
        logger.debug(">>> Entering delete_many(keys=%s,version=%s)", keys, version)
        keys = [self.make_and_validate_key(key, version=version) for key in keys]
        logger.debug("delete_many(keys=%s,version=%s): keys → %s", keys, version, keys)
        self._cache.delete_multi(keys)
        logger.debug("<<< Exiting delete_many(keys=%s,version=%s)", keys, version)

    def clear(self):
        logger.debug(">>> Entering clear()")
        self._cache.flush_all()
        logger.debug("<<< Exiting clear()")

    def validate_key(self, key):
        logger.debug(">>> Entering validate_key(key=%s)", key)
        for warning in memcache_key_warnings(key):
            raise InvalidCacheKey(warning)
            logger.debug("<<< Exiting validate_key(key=%s)", key)


class PyLibMCCache(BaseMemcachedCache):
    "An implementation of a cache binding using pylibmc"

    def __init__(self, server, params):
        import pylibmc

        super().__init__(
            server, params, library=pylibmc, value_not_found_exception=pylibmc.NotFound
        )

    logger.debug(">>> Entering __init__(server=%s,params=%s)", server, params)
    logger.debug("__init__(self=%s,server=%s,params=%s): self._options → %s", self, server, params, self._options)
    logger.debug("__init__(self=%s,server=%s,params=%s): self._class → %s", self, server, params, self._class)
    @property
    def client_servers(self):
        logger.debug(">>> Entering client_servers()")
        output = []
        for server in self._servers:
            output.append(server.removeprefix("unix:"))
        return output

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        key = self.make_and_validate_key(key, version=version)
        if timeout == 0:
            return self._cache.delete(key)
        return self._cache.touch(key, self.get_backend_timeout(timeout))

    def close(self, **kwargs):
        # libmemcached manages its own connections. Don't call disconnect_all()
        # as it resets the failover state and creates unnecessary reconnects.
        pass


class PyMemcacheCache(BaseMemcachedCache):
    """An implementation of a cache binding using pymemcache."""

    def __init__(self, server, params):
        logger.debug(">>> Entering __init__(server=%s,params=%s)", server, params)
        import pymemcache.serde

        super().__init__(
            server, params, library=pymemcache, value_not_found_exception=KeyError
        )
        self._class = self._lib.HashClient
        self._options = {
            "allow_unicode_keys": True,
            "default_noreply": False,
            "serde": pymemcache.serde.pickle_serde,
            **self._options,
        }
