"Dummy cache backend"

from django.core.cache.backends.base import DEFAULT_TIMEOUT, BaseCache
import logging
logger = logging.getLogger("django.contrib.auth")


class DummyCache(BaseCache):
    def __init__(self, host, *args, **kwargs):
        super().__init__(*args, **kwargs)
        logger.warning("ENTERING: __init__() method")

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: add() method")
        logger.warning("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, key, value, timeout, version)
        logger.warning("ENTERING: add() method")
        return True

    def get(self, key, default=None, version=None):
        self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: get() method")
        logger.warning("get(self,key,default,version)=%s,%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, key, default, version)
        logger.warning("ENTERING: get() method")
        return default

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        logger.warning("ENTERING: set() method")
        self.make_and_validate_key(key, version=version)

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: touch() method")
        logger.warning("ENTERING: touch() method")
        return False

    def delete(self, key, version=None):
        self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: delete() method")
        logger.warning("delete(self,key,version)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, key, version)
        logger.warning("ENTERING: delete() method")
        return False

    def has_key(self, key, version=None):
        self.make_and_validate_key(key, version=version)
        logger.info("ENTERING: has_key() method")
        logger.warning("ENTERING: has_key() method")
        return False

    def clear(self):
        pass
        logger.info("ENTERING: clear() method")
        logger.warning("ENTERING: clear() method")
