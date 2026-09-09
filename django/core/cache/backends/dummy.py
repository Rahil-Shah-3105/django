"Dummy cache backend"

from django.core.cache.backends.base import DEFAULT_TIMEOUT, BaseCache
import logging
logger = logging.getLogger("django.contrib.auth")


class DummyCache(BaseCache):
    def __init__(self, host, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        self.make_and_validate_key(key, version=version)
        logger.info("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, value, timeout, version)
        logger.info("add(self,key,value,timeout,version)=%s,%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, value, timeout, version)
        return True

    def get(self, key, default=None, version=None):
        self.make_and_validate_key(key, version=version)
        logger.info("get(self,key,default,version)=%s,%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, default, version)
        logger.info("get(self,key,default,version)=%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, default, version)
        return default

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        logger.info("set(self,key,value,timeout,version)=%s,%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, value, timeout, version)
        logger.info("set(self,key,value,timeout,version)=%s,%s,%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, value, timeout, version)
        self.make_and_validate_key(key, version=version)

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        self.make_and_validate_key(key, version=version)
        logger.info("touch(self,key,timeout,version)=%s,%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, timeout, version)
        logger.info("touch(self,key,timeout,version)=%s,%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, timeout, version)
        return False

    def delete(self, key, version=None):
        self.make_and_validate_key(key, version=version)
        logger.info("delete(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, version)
        logger.info("delete(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, version)
        return False

    def has_key(self, key, version=None):
        self.make_and_validate_key(key, version=version)
        logger.info("has_key(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, key, version)
        logger.info("has_key(self,key,version)=%s,%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, key, version)
        return False

    def clear(self):
        pass
