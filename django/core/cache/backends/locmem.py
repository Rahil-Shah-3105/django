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
        self._cache = _caches.setdefault(name, OrderedDict())
        logger.warning("ENTERING: __init__() method")
        self._expire_info = _expire_info.setdefault(name, {})
        self._lock = _locks.setdefault(name, Lock())

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: add() method")
        pickled = pickle.dumps(value, self.pickle_protocol)
        with self._lock:
            if self._has_expired(key):
                self._set(key, pickled, timeout)
                return True
            logger.warning("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, key, value, timeout, version)
            return False

    def get(self, key, default=None, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: get() method")
        with self._lock:
            if self._has_expired(key):
                self._delete(key)
                return default
            pickled = self._cache[key]
            self._cache.move_to_end(key, last=False)
        logger.warning("get(self,key,default,version)=%s,%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, key, default, version)
        return pickle.loads(pickled)

    def _set(self, key, value, timeout=DEFAULT_TIMEOUT):
        if len(self._cache) >= self._max_entries:
            logger.info("ENTERING: _set() method")
            self._cull()
        self._cache[key] = value
        self._cache.move_to_end(key, last=False)
        self._expire_info[key] = self.get_backend_timeout(timeout)

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: set() method")
        pickled = pickle.dumps(value, self.pickle_protocol)
        with self._lock:
            self._set(key, pickled, timeout)
            logger.warning("set(self,key,value,timeout,version)=%s,%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, key, value, timeout, version)

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: touch() method")
        with self._lock:
            if self._has_expired(key):
                return False
            self._expire_info[key] = self.get_backend_timeout(timeout)
            return True

    def incr(self, key, delta=1, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: incr() method")
        with self._lock:
            if self._has_expired(key):
                self._delete(key)
                raise ValueError("Key '%s' not found" % key)
            pickled = self._cache[key]
            value = pickle.loads(pickled)
            new_value = value + delta
            pickled = pickle.dumps(new_value, self.pickle_protocol)
            self._cache[key] = pickled
            self._cache.move_to_end(key, last=False)
        return new_value

    def has_key(self, key, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: has_key() method")
        with self._lock:
            if self._has_expired(key):
                self._delete(key)
                return False
            return True

    def _has_expired(self, key):
        exp = self._expire_info.get(key, -1)
        logger.info("ENTERING: _has_expired() method")
        logger.warning("ENTERING: _has_expired() method")
        return exp is not None and exp <= time.time()

    def _cull(self):
        if self._cull_frequency == 0:
            logger.info("ENTERING: _cull() method")
            self._cache.clear()
            self._expire_info.clear()
        else:
            count = len(self._cache) // self._cull_frequency
            for i in range(count):
                key, _ = self._cache.popitem()
                del self._expire_info[key]

    def _delete(self, key):
        try:
            logger.info("ENTERING: _delete() method")
            del self._cache[key]
            del self._expire_info[key]
        except KeyError:
            return False
        return True

    def delete(self, key, version=None):
        key = self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: delete() method")
        logger.warning("delete(self,key,version)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, key, version)
        with self._lock:
            return self._delete(key)

    def clear(self):
        with self._lock:
            logger.info("ENTERING: clear() method")
            self._cache.clear()
            self._expire_info.clear()
