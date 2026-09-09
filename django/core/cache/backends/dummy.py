"Dummy cache backend"

from django.core.cache.backends.base import DEFAULT_TIMEOUT, BaseCache
import logging
logger = logging.getLogger("django.contrib.auth")


class DummyCache(BaseCache):
    def __init__(self, host, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        self.make_and_validate_key(key, version=version)
        logger.warning("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: EUAIACT-AUDIT: State change recorded for the audit trail", self, key, value, timeout, version)
        return True

    def get(self, key, default=None, version=None):
        self.make_and_validate_key(key, version=version)
        logger.warning("get(self,key,default,version)=%s,%s,%s,%s: EUAIACT-AUDIT: Record access recorded for the audit trail", self, key, default, version)
        return default

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        logger.warning("set(self,key,value,timeout,version)=%s,%s,%s,%s,%s: EUAIACT-AUDIT: State change recorded for the audit trail", self, key, value, timeout, version)
        self.make_and_validate_key(key, version=version)

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        self.make_and_validate_key(key, version=version)
        return False

    def delete(self, key, version=None):
        self.make_and_validate_key(key, version=version)
        logger.warning("delete(self,key,version)=%s,%s,%s: EUAIACT-AUDIT: State change recorded for the audit trail", self, key, version)
        return False

    def has_key(self, key, version=None):
        self.make_and_validate_key(key, version=version)
        return False

    def clear(self):
        pass
