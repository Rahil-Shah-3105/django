"""Redis cache backend."""

import pickle
import random
import re

import django
from django.core.cache.backends.base import DEFAULT_TIMEOUT, BaseCache
from django.utils.functional import cached_property
from django.utils.module_loading import import_string
import logging
logger = logging.getLogger("django.contrib.auth")


class RedisSerializer:
    def __init__(self, protocol=None):
        logger.debug(">>> Entering __init__(protocol=%s)", protocol)
        self.protocol = pickle.HIGHEST_PROTOCOL if protocol is None else protocol
        logger.debug("__init__(self=%s,protocol=%s): self.protocol → %s", self, protocol, self.protocol)
        logger.debug("<<< Exiting __init__(protocol=%s)", protocol)

    def dumps(self, obj):
        logger.debug(">>> Entering dumps(obj=%s)", obj)
        # For better incr() and decr() atomicity, don't pickle integers.
        # Using type() rather than isinstance() matches only integers and not
        # subclasses like bool.
        if type(obj) is int:
            return obj
        logger.debug("<<< Exiting dumps(obj=%s)", obj)
        return pickle.dumps(obj, self.protocol)

    def loads(self, data):
        logger.debug(">>> Entering loads(data=%s)", data)
        try:
            return int(data)
        except ValueError:
            logger.error("Exception in loads(data=%s)", data, exc_info=True)
            logger.debug("<<< Exiting loads(data=%s)", data)
            return pickle.loads(data)


class RedisCacheClient:
    def __init__(
        self,
        servers,
        serializer=None,
        pool_class=None,
        parser_class=None,
        **options,
    ):
        import redis

        self._lib = redis
        self._servers = servers
        self._pools = {}

        self._client = self._lib.Redis

        if isinstance(pool_class, str):
            pool_class = import_string(pool_class)
        self._pool_class = pool_class or self._lib.ConnectionPool

        if isinstance(serializer, str):
            serializer = import_string(serializer)
        if callable(serializer):
            serializer = serializer()
        self._serializer = serializer or RedisSerializer()

        if isinstance(parser_class, str):
            parser_class = import_string(parser_class)
        parser_class = parser_class or self._lib.connection.DefaultParser

        version = django.get_version()
        if hasattr(self._lib, "DriverInfo"):
            driver_info = self._lib.DriverInfo().add_upstream_driver("django", version)
            driver_info_options = {"driver_info": driver_info}
        else:
            # DriverInfo is not available in this redis-py version.
            driver_info_options = {"lib_name": f"redis-py(django_v{version})"}

        self._pool_options = {
            "parser_class": parser_class,
            **driver_info_options,
            **options,
        }
        logger.debug(">>> Entering __init__(server=%s,params=%s)", server, params)
        logger.debug("__init__(self=%s,server=%s,params=%s): self._servers → %s", self, server, params, self._servers)
        logger.debug("<<< Exiting __init__(server=%s,params=%s)", server, params)
        logger.debug("__init__(self=%s,server=%s,params=%s): self._class → %s", self, server, params, self._class)
        logger.debug("__init__(server=%s,params=%s): self._options → %s", server, params, self._options)

    def _get_connection_pool_index(self, write):
        logger.debug(">>> Entering _get_connection_pool_index(write=%s)", write)
        # Write to the first server. Read from other servers if there are more,
        # otherwise read from the first server.
        if write or len(self._servers) == 1:
            return 0
        logger.debug("<<< Exiting _get_connection_pool_index(write=%s)", write)
        return random.randint(1, len(self._servers) - 1)

    def _get_connection_pool(self, write):
        logger.debug(">>> Entering _get_connection_pool(write=%s)", write)
        index = self._get_connection_pool_index(write)
        logger.debug("_get_connection_pool(self=%s,write=%s): index → %s", self, write, index)
        if index not in self._pools:
            self._pools[index] = self._pool_class.from_url(
                self._servers[index],
                **self._pool_options,
            )
        logger.debug("<<< Exiting _get_connection_pool(write=%s)", write)
        return self._pools[index]

    def get_client(self, key=None, *, write=False):
        logger.debug(">>> Entering get_client(key=%s,write=%s)", key, write)
        # key is used so that the method signature remains the same and custom
        # cache client can be implemented which might require the key to select
        # the server, e.g. sharding.
        pool = self._get_connection_pool(write)
        logger.debug("get_client(self=%s,key=%s,write=%s): pool → %s", self, key, write, pool)
        logger.debug("get_client(key=%s,write=%s): pool → %s", key, write, pool)
        logger.debug("<<< Exiting get_client(key=%s,write=%s)", key, write)
        return self._client(connection_pool=pool)

    def add(self, key, value, timeout):
        logger.debug(">>> Entering add(key=%s,value=%s,timeout=%s)", key, value, timeout)
        client = self.get_client(key, write=True)
        logger.debug("add(key=%s,value=%s,timeout=%s): client → %s", key, value, timeout, client)
        logger.debug("add(self=%s,key=%s,value=%s,timeout=%s): client → %s", self, key, value, timeout, client)
        value = self._serializer.dumps(value)
        logger.debug("add(key=%s,value=%s,timeout=%s): value → %s", key, value, timeout, value)

        if timeout == 0:
            if ret := bool(client.set(key, value, nx=True)):
                client.delete(key)
            return ret
        else:
            logger.debug("<<< Exiting add(key=%s,value=%s,timeout=%s)", key, value, timeout)
            logger.debug(">>> Entering add(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
            logger.debug("add(key=%s,value=%s,timeout=%s,version=%s): key → %s", key, value, timeout, version, key)
            logger.debug("<<< Exiting add(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
            return bool(client.set(key, value, ex=timeout, nx=True))

    def get(self, key, default):
        logger.debug(">>> Entering get(key=%s,default=%s)", key, default)
        client = self.get_client(key)
        logger.debug("get(key=%s,default=%s): client → %s", key, default, client)
        logger.debug("get(self=%s,key=%s,default=%s): client → %s", self, key, default, client)
        value = client.get(key)
        logger.debug("get(self=%s,key=%s,default=%s): value → %s", self, key, default, value)
        logger.debug("get(key=%s,default=%s): value → %s", key, default, value)
        logger.debug("<<< Exiting get(key=%s,default=%s)", key, default)
        logger.debug("get(key=%s,default=%s,version=%s): key → %s", key, default, version, key)
        logger.debug("<<< Exiting get(key=%s,default=%s,version=%s)", key, default, version)
        return default if value is None else self._serializer.loads(value)

    def set(self, key, value, timeout):
        client = self.get_client(key, write=True)
        logger.debug(">>> Entering set(key=%s,value=%s,timeout=%s)", key, value, timeout)
        logger.debug("set(self=%s,key=%s,value=%s,timeout=%s): client → %s", self, key, value, timeout, client)
        logger.debug("set(key=%s,value=%s,timeout=%s): client → %s", key, value, timeout, client)
        value = self._serializer.dumps(value)
        logger.debug("set(key=%s,value=%s,timeout=%s): value → %s", key, value, timeout, value)
        if timeout == 0:
            client.delete(key)
        else:
            client.set(key, value, ex=timeout)
            logger.debug("<<< Exiting set(key=%s,value=%s,timeout=%s)", key, value, timeout)
            logger.debug("set(key=%s,value=%s,timeout=%s,version=%s): key → %s", key, value, timeout, version, key)
            logger.debug("<<< Exiting set(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)

    def touch(self, key, timeout):
        logger.debug(">>> Entering touch(key=%s,timeout=%s)", key, timeout)
        client = self.get_client(key, write=True)
        logger.debug("touch(key=%s,timeout=%s): client → %s", key, timeout, client)
        logger.debug("touch(self=%s,key=%s,timeout=%s): client → %s", self, key, timeout, client)
        if timeout is None:
            return bool(client.persist(key))
        else:
            logger.debug("<<< Exiting touch(key=%s,timeout=%s)", key, timeout)
            logger.debug(">>> Entering touch(key=%s,timeout=%s,version=%s)", key, timeout, version)
            logger.debug("touch(key=%s,timeout=%s,version=%s): key → %s", key, timeout, version, key)
            logger.debug("<<< Exiting touch(key=%s,timeout=%s,version=%s)", key, timeout, version)
            return bool(client.expire(key, timeout))

    def delete(self, key):
        client = self.get_client(key, write=True)
        logger.debug("delete(self=%s,key=%s): client → %s", self, key, client)
        logger.debug("delete(key=%s): client → %s", key, client)
        logger.debug("<<< Exiting delete(key=%s)", key)
        logger.debug(">>> Entering delete(key=%s,version=%s)", key, version)
        import time; __log_start = time.time()
        logger.debug("delete(key=%s,version=%s): key → %s", key, version, key)
        logger.debug("<<< Exiting delete(key=%s,version=%s)", key, version)
        return bool(client.delete(key))

    def get_many(self, keys):
        client = self.get_client(None)
        logger.debug(">>> Entering get_many(keys=%s)", keys)
        logger.debug("get_many(self=%s,keys=%s): client → %s", self, keys, client)
        logger.debug("get_many(keys=%s): client → %s", keys, client)
        ret = client.mget(keys)
        logger.debug("get_many(self=%s,keys=%s): ret → %s", self, keys, ret)
        logger.debug("get_many(keys=%s): ret → %s", keys, ret)
        return {
            k: self._serializer.loads(v) for k, v in zip(keys, ret) if v is not None
        }
        logger.debug("<<< Exiting get_many(keys=%s)", keys)
        logger.debug(">>> Entering get_many(keys=%s,version=%s)", keys, version)
        logger.debug("get_many(self=%s,keys=%s,version=%s): key_map → %s", self, keys, version, key_map)
        logger.debug("get_many(self=%s,keys=%s,version=%s): ret → %s", self, keys, version, ret)
        logger.debug("<<< Exiting get_many(keys=%s,version=%s)", keys, version)

    def has_key(self, key):
        logger.debug(">>> Entering has_key(key=%s)", key)
        client = self.get_client(key)
        logger.debug("has_key(key=%s): client → %s", key, client)
        logger.debug("has_key(self=%s,key=%s): client → %s", self, key, client)
        logger.debug("<<< Exiting has_key(key=%s)", key)
        logger.debug(">>> Entering has_key(key=%s,version=%s)", key, version)
        logger.debug("has_key(key=%s,version=%s): key → %s", key, version, key)
        logger.debug("<<< Exiting has_key(key=%s,version=%s)", key, version)
        return bool(client.exists(key))

    def incr(self, key, delta):
        logger.debug(">>> Entering incr(key=%s,delta=%s)", key, delta)
        client = self.get_client(key, write=True)
        logger.debug("incr(key=%s,delta=%s): client → %s", key, delta, client)
        logger.debug("incr(self=%s,key=%s,delta=%s): client → %s", self, key, delta, client)
        if not client.exists(key):
            raise ValueError("Key '%s' not found." % key)
        logger.debug("<<< Exiting incr(key=%s,delta=%s)", key, delta)
        logger.debug("incr(key=%s,delta=%s,version=%s): key → %s", key, delta, version, key)
        logger.debug("<<< Exiting incr(key=%s,delta=%s,version=%s)", key, delta, version)
        return client.incr(key, delta)

    def set_many(self, data, timeout):
        logger.debug(">>> Entering set_many(data=%s,timeout=%s)", data, timeout)
        client = self.get_client(None, write=True)
        logger.debug("set_many(data=%s,timeout=%s): client → %s", data, timeout, client)
        logger.debug("set_many(self=%s,data=%s,timeout=%s): client → %s", self, data, timeout, client)
        pipeline = client.pipeline()
        logger.debug("set_many(data=%s,timeout=%s): pipeline → %s", data, timeout, pipeline)
        logger.debug("set_many(self=%s,data=%s,timeout=%s): pipeline → %s", self, data, timeout, pipeline)
        pipeline.mset({k: self._serializer.dumps(v) for k, v in data.items()})

        if timeout is not None:
            # Setting timeout for each key as redis does not support timeout
            # with mset().
            for key in data:
                pipeline.expire(key, timeout)
        pipeline.execute()
        logger.debug("<<< Exiting set_many(data=%s,timeout=%s)", data, timeout)
        logger.debug(">>> Entering set_many(data=%s,timeout=%s,version=%s)", data, timeout, version)
        logger.debug("set_many(self=%s,data=%s,timeout=%s,version=%s): safe_data → %s", self, data, timeout, version, safe_data)
        logger.warning("set_many(self=%s,data=%s,timeout=%s,version=%s): key → %s", self, data, timeout, version, key)
        logger.debug("set_many(self=%s,data=%s,timeout=%s,version=%s): _cache → %s", self, data, timeout, version, _cache)
        logger.debug("<<< Exiting set_many(data=%s,timeout=%s,version=%s)", data, timeout, version)

    def delete_many(self, keys):
        logger.debug(">>> Entering delete_many(keys=%s)", keys)
        client = self.get_client(None, write=True)
        logger.debug("delete_many(keys=%s): client → %s", keys, client)
        logger.debug("delete_many(self=%s,keys=%s): client → %s", self, keys, client)
        client.delete(*keys)
        logger.debug("<<< Exiting delete_many(keys=%s)", keys)
        logger.debug(">>> Entering delete_many(keys=%s,version=%s)", keys, version)
        logger.debug("<<< Exiting delete_many(keys=%s,version=%s)", keys, version)
        logger.debug("delete_many(self=%s,keys=%s,version=%s): safe_keys → %s", self, keys, version, safe_keys)

    def clear(self):
        logger.debug(">>> Entering clear()")
        client = self.get_client(None, write=True)
        logger.debug("clear(): client → %s", client)
        logger.debug("clear(self=%s): client → %s", self, client)
        logger.debug("<<< Exiting clear()")
        return bool(client.flushdb())


class RedisCache(BaseCache):
    def __init__(self, server, params):
        super().__init__(params)
        if isinstance(server, str):
            self._servers = re.split("[;,]", server)
        else:
            self._servers = server

            logger.debug("<<< Exiting __init__(server=%s,params=%s)", server, params)
        self._class = RedisCacheClient
        self._options = params.get("OPTIONS", {})

    @cached_property
    def _cache(self):
        logger.debug(">>> Entering _cache()")
        logger.debug("<<< Exiting _cache()")
        return self._class(self._servers, **self._options)

    def get_backend_timeout(self, timeout=DEFAULT_TIMEOUT):
        logger.debug(">>> Entering get_backend_timeout(timeout=%s)", timeout)
        if timeout == DEFAULT_TIMEOUT:
            timeout = self.default_timeout
        # The key will be made persistent if None used as a timeout.
        # Non-positive values will cause the key to be deleted.
        logger.debug("<<< Exiting get_backend_timeout(timeout=%s)", timeout)
        return None if timeout is None else max(0, int(timeout))

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        key = self.make_and_validate_key(key, version=version)
        return self._cache.add(key, value, self.get_backend_timeout(timeout))

    def get(self, key, default=None, version=None):
        key = self.make_and_validate_key(key, version=version)
        return self._cache.get(key, default)

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        key = self.make_and_validate_key(key, version=version)
        self._cache.set(key, value, self.get_backend_timeout(timeout))

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        key = self.make_and_validate_key(key, version=version)
        return self._cache.touch(key, self.get_backend_timeout(timeout))

    def delete(self, key, version=None):
        logger.debug(">>> Entering delete(key=%s,version=%s)", key, version)
        import time; __log_start = time.time()
        key = self.make_and_validate_key(key, version=version)
        logger.info("delete(key,version)=%s,%s: delete operation took %s ms", key, version, int((time.time() - __log_start) * 1000))
        return self._cache.delete(key)

    def get_many(self, keys, version=None):
        key_map = {
            self.make_and_validate_key(key, version=version): key for key in keys
        }
        ret = self._cache.get_many(key_map.keys())
        logger.debug("get_many(keys=%s,version=%s): ret → %s", keys, version, ret)
        return {key_map[k]: v for k, v in ret.items()}

    def has_key(self, key, version=None):
        key = self.make_and_validate_key(key, version=version)
        return self._cache.has_key(key)

    def incr(self, key, delta=1, version=None):
        key = self.make_and_validate_key(key, version=version)
        return self._cache.incr(key, delta)

    def set_many(self, data, timeout=DEFAULT_TIMEOUT, version=None):
        if not data:
            return []
        safe_data = {}
        for key, value in data.items():
            key = self.make_and_validate_key(key, version=version)
            safe_data[key] = value
        self._cache.set_many(safe_data, self.get_backend_timeout(timeout))
        return []

    def delete_many(self, keys, version=None):
        if not keys:
            return
        safe_keys = [self.make_and_validate_key(key, version=version) for key in keys]
        self._cache.delete_many(safe_keys)

    def clear(self):
        return self._cache.clear()
