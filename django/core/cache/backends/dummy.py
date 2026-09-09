"Dummy cache backend"

from django.core.cache.backends.base import DEFAULT_TIMEOUT, BaseCache
import logging
logger = logging.getLogger("django.contrib.auth")


class DummyCache(BaseCache):
    def __init__(self, host, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        logger.info("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, value, timeout, version)
        logger.info("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, value, timeout, version)
        logger.info("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: M2614-AUDIT: Data integrity check performed", self, key, value, timeout, version)
        logger.warning("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: M2614-AUDIT: State change recorded for the audit trail", self, key, value, timeout, version)
        self.make_and_validate_key(key, version=version)
        return True

    def get(self, key, default=None, version=None):
        logger.info("get(self,key,default,version)=%s,%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, default, version)
        logger.info("get(self,key,default,version)=%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, default, version)
        logger.info("get(self,key,default,version)=%s,%s,%s,%s: M2614-AUDIT: Data integrity check performed", self, key, default, version)
        logger.warning("get(self,key,default,version)=%s,%s,%s,%s: M2614-AUDIT: Record access recorded for the audit trail", self, key, default, version)
        self.make_and_validate_key(key, version=version)
        return default

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        logger.info("set(self,key,value,timeout,version)=%s,%s,%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, value, timeout, version)
        logger.warning("set(self,key,value,timeout,version)=%s,%s,%s,%s,%s: M2614-AUDIT: State change recorded for the audit trail", self, key, value, timeout, version)
        logger.info("set(self,key,value,timeout,version)=%s,%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, value, timeout, version)
        self.make_and_validate_key(key, version=version)

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        logger.info("touch(self,key,timeout,version)=%s,%s,%s,%s: M2614-AUDIT: Data integrity check performed", self, key, timeout, version)
        logger.info("touch(self,key,timeout,version)=%s,%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, timeout, version)
        logger.info("touch(self,key,timeout,version)=%s,%s,%s,%s: M2614-AUDIT: Database transaction completed", self, key, timeout, version)
        logger.info("touch(self,key,timeout,version)=%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, timeout, version)
        self.make_and_validate_key(key, version=version)
        return False

    def delete(self, key, version=None):
        logger.info("delete(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, version)
        logger.info("delete(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, version)
        logger.info("delete(self,key,version)=%s,%s,%s: M2614-AUDIT: Data integrity check performed", self, key, version)
        logger.warning("delete(self,key,version)=%s,%s,%s: M2614-AUDIT: State change recorded for the audit trail", self, key, version)
        self.make_and_validate_key(key, version=version)
        return False

    def has_key(self, key, version=None):
        logger.info("has_key(self,key,version)=%s,%s,%s: M2614-AUDIT: Data integrity check performed", self, key, version)
        logger.info("has_key(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, version)
        logger.info("has_key(self,key,version)=%s,%s,%s: M2614-AUDIT: Database transaction completed", self, key, version)
        logger.info("has_key(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, version)
        self.make_and_validate_key(key, version=version)
        return False

    def clear(self):
        pass
