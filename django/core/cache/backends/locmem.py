"Thread-safe in-memory cache backend."

import pickle
import time
from collections import OrderedDict
from threading import Lock

from django.core.cache.backends.base import DEFAULT_TIMEOUT, BaseCache
import logging
logger = logging.getLogger("django.contrib.auth")

# Global in-memory store of cache data. Keyed by name, to provide
# multiple named local memory caches.
_caches = {}
_expire_info = {}
_locks = {}


class LocMemCache(BaseCache):
    pickle_protocol = pickle.HIGHEST_PROTOCOL

    def __init__(self, name, params):
        super().__init__(params)
        logger.debug(">>> Entering __init__(name=%s,params=%s)", name, params)
        logger.debug("__init__(self=%s,name=%s,params=%s): _caches → %s", self, name, params, _caches)
        logger.debug("__init__(self=%s,name=%s,params=%s): _expire_info → %s", self, name, params, _expire_info)
        logger.debug("__init__(self=%s,name=%s,params=%s): _locks → %s", self, name, params, _locks)
        self._cache = _caches.setdefault(name, OrderedDict())
        logger.debug("__init__(name=%s,params=%s): self._cache → %s", name, params, self._cache)
        self._expire_info = _expire_info.setdefault(name, {})
        logger.debug("__init__(name=%s,params=%s): self._expire_info → %s", name, params, self._expire_info)
        self._lock = _locks.setdefault(name, Lock())
        logger.debug("<<< Exiting __init__(name=%s,params=%s)", name, params)

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.debug(">>> Entering add(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
        logger.debug("add(key=%s,value=%s,timeout=%s,version=%s): key → %s", key, value, timeout, version, key)
        pickled = pickle.dumps(value, self.pickle_protocol)
        logger.debug("add(key=%s,value=%s,timeout=%s,version=%s): pickled → %s", key, value, timeout, version, pickled)
        logger.debug("add(self=%s,key=%s,value=%s,timeout=%s,version=%s): pickled → %s", self, key, value, timeout, version, pickled)
        with self._lock:
            if self._has_expired(key):
                self._set(key, pickled, timeout)
                logger.error("Exception in add(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version, exc_info=True)
                return True
            logger.debug("<<< Exiting add(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
            return False

    def get(self, key, default=None, version=None):
        logger.debug(">>> Entering get(key=%s,default=%s,version=%s)", key, default, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("get(key=%s,default=%s,version=%s): key → %s", key, default, version, key)
        with self._lock:
            logger.error("Exception in get(key=%s,default=%s,version=%s)", key, default, version, exc_info=True)
            if self._has_expired(key):
                self._delete(key)
                return default
            pickled = self._cache[key]
            logger.debug("get(self=%s,key=%s,default=%s,version=%s): pickled → %s", self, key, default, version, pickled)
            self._cache.move_to_end(key, last=False)
        logger.debug("<<< Exiting get(key=%s,default=%s,version=%s)", key, default, version)
        return pickle.loads(pickled)

    def _set(self, key, value, timeout=DEFAULT_TIMEOUT):
        logger.debug(">>> Entering _set(key=%s,value=%s,timeout=%s)", key, value, timeout)
        if len(self._cache) >= self._max_entries:
            self._cull()
        self._cache[key] = value
        self._cache.move_to_end(key, last=False)
        self._expire_info[key] = self.get_backend_timeout(timeout)
        logger.debug("<<< Exiting _set(key=%s,value=%s,timeout=%s)", key, value, timeout)

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        logger.debug(">>> Entering set(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("set(key=%s,value=%s,timeout=%s,version=%s): key → %s", key, value, timeout, version, key)
        pickled = pickle.dumps(value, self.pickle_protocol)
        logger.debug("set(key=%s,value=%s,timeout=%s,version=%s): pickled → %s", key, value, timeout, version, pickled)
        logger.debug("set(self=%s,key=%s,value=%s,timeout=%s,version=%s): pickled → %s", self, key, value, timeout, version, pickled)
        with self._lock:
            self._set(key, pickled, timeout)
            logger.debug("<<< Exiting set(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
            logger.error("Exception in set(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version, exc_info=True)

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        logger.debug(">>> Entering touch(key=%s,timeout=%s,version=%s)", key, timeout, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("touch(key=%s,timeout=%s,version=%s): key → %s", key, timeout, version, key)
        with self._lock:
            logger.error("Exception in touch(key=%s,timeout=%s,version=%s)", key, timeout, version, exc_info=True)
            if self._has_expired(key):
                return False
            self._expire_info[key] = self.get_backend_timeout(timeout)
            logger.debug("<<< Exiting touch(key=%s,timeout=%s,version=%s)", key, timeout, version)
            return True

    def incr(self, key, delta=1, version=None):
        logger.debug(">>> Entering incr(key=%s,delta=%s,version=%s)", key, delta, version)
        logger.debug("incr(key=%s,delta=%s,version=%s): pickled → %s", key, delta, version, pickled)
        logger.debug("incr(key=%s,delta=%s,version=%s): value → %s", key, delta, version, value)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("incr(key=%s,delta=%s,version=%s): key → %s", key, delta, version, key)
        with self._lock:
            logger.error("Exception in incr(key=%s,delta=%s,version=%s)", key, delta, version, exc_info=True)
            if self._has_expired(key):
                self._delete(key)
                raise ValueError("Key '%s' not found" % key)
            pickled = self._cache[key]
            value = pickle.loads(pickled)
            logger.debug("incr(self=%s,key=%s,delta=%s,version=%s): value → %s", self, key, delta, version, value)
            new_value = value + delta
            logger.debug("incr(self=%s,key=%s,delta=%s,version=%s): new_value → %s", self, key, delta, version, new_value)
            pickled = pickle.dumps(new_value, self.pickle_protocol)
            logger.debug("incr(self=%s,key=%s,delta=%s,version=%s): pickled → %s", self, key, delta, version, pickled)
            self._cache[key] = pickled
            self._cache.move_to_end(key, last=False)
        logger.debug("<<< Exiting incr(key=%s,delta=%s,version=%s)", key, delta, version)
        return new_value

    def has_key(self, key, version=None):
        logger.debug(">>> Entering has_key(key=%s,version=%s)", key, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("has_key(key=%s,version=%s): key → %s", key, version, key)
        with self._lock:
            logger.error("Exception in has_key(key=%s,version=%s)", key, version, exc_info=True)
            if self._has_expired(key):
                self._delete(key)
                return False
            logger.debug("<<< Exiting has_key(key=%s,version=%s)", key, version)
            return True

    def _has_expired(self, key):
        logger.debug(">>> Entering _has_expired(key=%s)", key)
        exp = self._expire_info.get(key, -1)
        logger.debug("_has_expired(key=%s): exp → %s", key, exp)
        logger.debug("_has_expired(self=%s,key=%s): exp → %s", self, key, exp)
        logger.debug("<<< Exiting _has_expired(key=%s)", key)
        return exp is not None and exp <= time.time()

    def _cull(self):
        logger.debug(">>> Entering _cull()")
        if self._cull_frequency == 0:
            self._cache.clear()
            self._expire_info.clear()
        else:
            count = len(self._cache) // self._cull_frequency
            logger.debug("_cull(self=%s): count → %s", self, count)
            logger.debug("_cull(): count → %s", count)
            for i in range(count):
                key, _ = self._cache.popitem()
                del self._expire_info[key]
                logger.debug("<<< Exiting _cull()")

    def _delete(self, key):
        logger.debug(">>> Entering _delete(key=%s)", key)
        try:
            del self._cache[key]
            del self._expire_info[key]
        except KeyError:
            logger.error("Exception in _delete(key=%s)", key, exc_info=True)
            return False
        logger.debug("<<< Exiting _delete(key=%s)", key)
        return True

    def delete(self, key, version=None):
        logger.debug(">>> Entering delete(key=%s,version=%s)", key, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("delete(key=%s,version=%s): key → %s", key, version, key)
        with self._lock:
            logger.error("Exception in delete(key=%s,version=%s)", key, version, exc_info=True)
            logger.debug("<<< Exiting delete(key=%s,version=%s)", key, version)
            return self._delete(key)

    def clear(self):
        logger.debug(">>> Entering clear()")
        with self._lock:
            logger.error("Exception in clear()", exc_info=True)
            self._cache.clear()
            logger.debug("<<< Exiting clear()")
            self._expire_info.clear()
