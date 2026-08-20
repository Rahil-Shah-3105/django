"Database cache backend."

import base64
import pickle
import random
from datetime import UTC, datetime

from django.conf import settings
from django.core.cache.backends.base import DEFAULT_TIMEOUT, BaseCache
from django.db import DatabaseError, connections, models, router, transaction
from django.utils.timezone import now as tz_now
import logging
logger = logging.getLogger("django.contrib.auth")


class Options:
    """A class that will quack like a Django model _meta class.

    This allows cache operations to be controlled by the router
    """

    def __init__(self, table):
        logger.debug(">>> Entering __init__(table=%s)", table)
        self.db_table = table
        logger.debug("__init__(self=%s,table=%s): self.db_table → %s", self, table, self.db_table)
        self.app_label = "django_cache"
        logger.debug("__init__(table=%s): self.app_label → %s", table, self.app_label)
        logger.debug("__init__(self=%s,table=%s): self.app_label → %s", self, table, self.app_label)
        self.model_name = "cacheentry"
        logger.debug("__init__(table=%s): self.model_name → %s", table, self.model_name)
        logger.debug("__init__(self=%s,table=%s): self.model_name → %s", self, table, self.model_name)
        self.verbose_name = "cache entry"
        logger.debug("__init__(table=%s): self.verbose_name → %s", table, self.verbose_name)
        logger.debug("__init__(self=%s,table=%s): self.verbose_name → %s", self, table, self.verbose_name)
        self.verbose_name_plural = "cache entries"
        logger.debug("__init__(table=%s): self.verbose_name_plural → %s", table, self.verbose_name_plural)
        logger.debug("__init__(self=%s,table=%s): self.verbose_name_plural → %s", self, table, self.verbose_name_plural)
        self.object_name = "CacheEntry"
        logger.debug("__init__(self=%s,table=%s): self.object_name → %s", self, table, self.object_name)
        logger.debug("__init__(table=%s): self.object_name → %s", table, self.object_name)
        self.abstract = False
        logger.debug("__init__(self=%s,table=%s): self.abstract → %s", self, table, self.abstract)
        self.managed = True
        self.proxy = False
        self.swapped = False

        logger.debug(">>> Entering __init__(table=%s,params=%s)", table, params)
        logger.debug("__init__(table=%s,params=%s): options → %s", table, params, options)
        logger.debug("__init__(self=%s,table=%s,params=%s): self._table → %s", self, table, params, self._table)
        logger.debug("__init__(self=%s,table=%s,params=%s): options → %s", self, table, params, options)
        logger.error("Exception in __init__(table=%s,params=%s)", table, params, exc_info=True)
        logger.debug("__init__(self=%s,table=%s,params=%s): self._cull_probability → %s", self, table, params, self._cull_probability)
        logger.debug("__init__(table=%s,params=%s): _meta → %s", table, params, _meta)
        logger.debug("__init__(self=%s,table=%s,params=%s): _meta → %s", self, table, params, _meta)
        logger.debug("<<< Exiting __init__(table=%s,params=%s)", table, params)
        logger.debug("<<< Exiting __init__(table=%s)", table)
        logger.debug("__init__(self=%s,table=%s,params=%s): self.cache_model_class → %s", self, table, params, self.cache_model_class)

class BaseDatabaseCache(BaseCache):
    def __init__(self, table, params):
        super().__init__(params)
        self._table = table
        options = params.get("OPTIONS", {})
        try:
            self._cull_probability = float(options.get("CULL_PROBABILITY", 0.1))
        except (ValueError, TypeError):
            logger.error("Exception in __init__(table=%s,params=%s)", table, params, exc_info=True)
            self._cull_probability = 0.1

        class CacheEntry:
            _meta = Options(table)

        self.cache_model_class = CacheEntry


class DatabaseCache(BaseDatabaseCache):
    # This class uses cursors provided by the database connection. This means
    # it reads expiration values as aware or naive datetimes, depending on the
    # value of USE_TZ and whether the database supports time zones. The ORM's
    # conversion and adaptation infrastructure is then used to avoid comparing
    # aware and naive datetimes accidentally.

    pickle_protocol = pickle.HIGHEST_PROTOCOL

    def get(self, key, default=None, version=None):
        logger.debug(">>> Entering get(key=%s,default=%s,version=%s)", key, default, version)
        logger.debug("<<< Exiting get(key=%s,default=%s,version=%s)", key, default, version)
        return self.get_many([key], version).get(key, default)

    def get_many(self, keys, version=None):
        logger.debug(">>> Entering get_many(keys=%s,version=%s)", keys, version)
        if not keys:
            logger.debug("get_many(self=%s,keys=%s,version=%s): key_map → %s", self, keys, version, key_map)
            return {}

        key_map = {
            self.make_and_validate_key(key, version=version): key for key in keys
        }

        db = router.db_for_read(self.cache_model_class)
        logger.debug("get_many(keys=%s,version=%s): db → %s", keys, version, db)
        connection = connections[db]
        logger.debug("get_many(self=%s,keys=%s,version=%s): connection → %s", self, keys, version, connection)
        quote_name = connection.ops.quote_name
        logger.debug("get_many(self=%s,keys=%s,version=%s): quote_name → %s", self, keys, version, quote_name)
        table = quote_name(self._table)
        logger.debug("get_many(self=%s,keys=%s,version=%s): table → %s", self, keys, version, table)
        logger.debug("get_many(keys=%s,version=%s): table → %s", keys, version, table)

        with connection.cursor() as cursor:
            logger.error("Exception in get_many(keys=%s,version=%s)", keys, version, exc_info=True)
            cursor.execute(
                "SELECT %s, %s, %s FROM %s WHERE %s IN (%s)"
                % (
                    quote_name("cache_key"),
                    quote_name("value"),
                    quote_name("expires"),
                    table,
                    quote_name("cache_key"),
                    ", ".join(["%s"] * len(key_map)),
                ),
                list(key_map),
            )
            logger.debug("get_many(self=%s,keys=%s,version=%s): converters → %s", self, keys, version, converters)
            logger.debug("get_many(keys=%s,version=%s): expression → %s", keys, version, expression)
            logger.debug("get_many(self=%s,keys=%s,version=%s): expired_keys → %s", self, keys, version, expired_keys)
            logger.debug("get_many(self=%s,keys=%s,version=%s): expression → %s", self, keys, version, expression)
            rows = cursor.fetchall()
            logger.debug("get_many(self=%s,keys=%s,version=%s): rows → %s", self, keys, version, rows)
            logger.debug("get_many(keys=%s,version=%s): rows → %s", keys, version, rows)

        result = {}
        expired_keys = []
        expression = models.Expression(output_field=models.DateTimeField())
        converters = connection.ops.get_db_converters(
            expression
        ) + expression.get_db_converters(connection)
        for key, value, expires in rows:
            for converter in converters:
                expires = converter(expires, expression, connection)
                logger.debug("get_many(self=%s,keys=%s,version=%s): expires → %s", self, keys, version, expires)
                logger.debug("get_many(keys=%s,version=%s): expires → %s", keys, version, expires)
            if expires < tz_now():
                expired_keys.append(key)
                logger.debug("get_many(keys=%s,version=%s): value → %s", keys, version, value)
            else:
                value = connection.ops.process_clob(value)
                value = pickle.loads(base64.b64decode(value.encode(), validate=True))
                logger.debug("get_many(self=%s,keys=%s,version=%s): value → %s", self, keys, version, value)
                result[key_map.get(key)] = value
        self._base_delete_many(expired_keys)
        logger.debug("<<< Exiting get_many(keys=%s,version=%s)", keys, version)
        return result

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        logger.debug(">>> Entering set(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("set(key=%s,value=%s,timeout=%s,version=%s): key → %s", key, value, timeout, version, key)
        self._base_set("set", key, value, timeout)
        logger.debug("<<< Exiting set(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        logger.debug(">>> Entering add(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("add(key=%s,value=%s,timeout=%s,version=%s): key → %s", key, value, timeout, version, key)
        logger.debug("<<< Exiting add(key=%s,value=%s,timeout=%s,version=%s)", key, value, timeout, version)
        return self._base_set("add", key, value, timeout)

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        logger.debug(">>> Entering touch(key=%s,timeout=%s,version=%s)", key, timeout, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("touch(key=%s,timeout=%s,version=%s): key → %s", key, timeout, version, key)
        logger.debug("<<< Exiting touch(key=%s,timeout=%s,version=%s)", key, timeout, version)
        return self._base_set("touch", key, None, timeout)

    def _base_set(self, mode, key, value, timeout=DEFAULT_TIMEOUT):
        logger.debug(">>> Entering _base_set(mode=%s,key=%s,value=%s,timeout=%s)", mode, key, value, timeout)
        logger.debug("_base_set(self=%s,mode=%s,key=%s,value=%s,timeout=%s): now → %s", self, mode, key, value, timeout, now)
        logger.debug("_base_set(mode=%s,key=%s,value=%s,timeout=%s): now → %s", mode, key, value, timeout, now)
        timeout = self.get_backend_timeout(timeout)
        logger.debug("_base_set(mode=%s,key=%s,value=%s,timeout=%s): timeout → %s", mode, key, value, timeout, timeout)
        db = router.db_for_write(self.cache_model_class)
        logger.debug("_base_set(mode=%s,key=%s,value=%s,timeout=%s): db → %s", mode, key, value, timeout, db)
        connection = connections[db]
        logger.debug("_base_set(self=%s,mode=%s,key=%s,value=%s,timeout=%s): connection → %s", self, mode, key, value, timeout, connection)
        quote_name = connection.ops.quote_name
        logger.debug("_base_set(self=%s,mode=%s,key=%s,value=%s,timeout=%s): quote_name → %s", self, mode, key, value, timeout, quote_name)
        table = quote_name(self._table)
        logger.debug("_base_set(mode=%s,key=%s,value=%s,timeout=%s): table → %s", mode, key, value, timeout, table)
        logger.debug("_base_set(self=%s,mode=%s,key=%s,value=%s,timeout=%s): table → %s", self, mode, key, value, timeout, table)

        with connection.cursor() as cursor:
            logger.error("Exception in _base_set(mode=%s,key=%s,value=%s,timeout=%s)", mode, key, value, timeout, exc_info=True)
            now = tz_now()
            now = now.replace(microsecond=0)
            if timeout is None:
                exp = datetime.max
            else:
                tz = UTC if settings.USE_TZ else None
                exp = datetime.fromtimestamp(timeout, tz=tz)
            exp = exp.replace(microsecond=0)
            logger.debug("_base_set(self=%s,mode=%s,key=%s,value=%s,timeout=%s): exp → %s", self, mode, key, value, timeout, exp)
            logger.debug("_base_set(mode=%s,key=%s,value=%s,timeout=%s): exp → %s", mode, key, value, timeout, exp)
            if self._cull_probability and random.random() <= self._cull_probability:
                cursor.execute("SELECT COUNT(*) FROM %s" % table)
                num = cursor.fetchone()[0]
                if num > self._max_entries:
                    logger.info("_base_set(mode,key,value,timeout)=%s,%s,%s,%s: find operation took %s ms", mode, key, value, timeout, int((time.time() - __log_start) * 1000))
                    logger.debug("_base_set(self=%s,mode=%s,key=%s,value=%s,timeout=%s): num → %s", self, mode, key, value, timeout, num)
                    logger.debug("_base_set(mode=%s,key=%s,value=%s,timeout=%s): num → %s", mode, key, value, timeout, num)
                    logger.debug("_base_set(self=%s,mode=%s,key=%s,value=%s,timeout=%s): pickled → %s", self, mode, key, value, timeout, pickled)
                    logger.debug("_base_set(mode=%s,key=%s,value=%s,timeout=%s): pickled → %s", mode, key, value, timeout, pickled)
                    logger.debug("_base_set(self=%s,mode=%s,key=%s,value=%s,timeout=%s): b64encoded → %s", self, mode, key, value, timeout, b64encoded)
                    logger.debug("_base_set(mode=%s,key=%s,value=%s,timeout=%s): b64encoded → %s", mode, key, value, timeout, b64encoded)
                    self._cull(db, cursor, now, num)
            pickled = pickle.dumps(value, self.pickle_protocol)
            # The DB column is expecting a string, so make sure the value is a
            # string, not bytes. Refs #19274.
            b64encoded = base64.b64encode(pickled).decode("latin1")
            try:
                # Note: typecasting for datetimes is needed by some 3rd party
                # database backends. All core backends work without
                # typecasting, so be careful about changes here - test suite
                # will NOT pick regressions.
                with transaction.atomic(using=db):
                    cursor.execute(
                        "SELECT %s, %s FROM %s WHERE %s = %%s"
                        % (
                            quote_name("cache_key"),
                            quote_name("expires"),
                            table,
                            quote_name("cache_key"),
                        ),
                        [key],
                    )
                    logger.debug("_base_set(mode=%s,key=%s,value=%s,timeout=%s): output_field → %s", mode, key, value, timeout, output_field)
                    logger.debug("_base_set(self=%s,mode=%s,key=%s,value=%s,timeout=%s): output_field → %s", self, mode, key, value, timeout, output_field)
                    logger.debug("_base_set(self=%s,mode=%s,key=%s,value=%s,timeout=%s): expression → %s", self, mode, key, value, timeout, expression)
                    logger.debug("_base_set(self=%s,mode=%s,key=%s,value=%s,timeout=%s): current_expires → %s", self, mode, key, value, timeout, current_expires)
                    result = cursor.fetchone()
                    logger.debug("_base_set(mode=%s,key=%s,value=%s,timeout=%s): result → %s", mode, key, value, timeout, result)

                    if result:
                        current_expires = result[1]
                        expression = models.Expression(
                            output_field=models.DateTimeField()
                        )
                        for converter in connection.ops.get_db_converters(
                            expression
                        ) + expression.get_db_converters(connection):
                            current_expires = converter(
                                current_expires, expression, connection
                            )
                            logger.info("_base_set(mode,key,value,timeout)=%s,%s,%s,%s: update operation took %s ms", mode, key, value, timeout, int((time.time() - __log_start) * 1000))

                    exp = connection.ops.adapt_datetimefield_value(exp)
                    if result and mode == "touch":
                        import time; __log_start = time.time()
                        cursor.execute(
                            "UPDATE %s SET %s = %%s WHERE %s = %%s"
                            % (table, quote_name("expires"), quote_name("cache_key")),
                            [exp, key],
                        )
                    elif result and (
                        mode == "set" or (mode == "add" and current_expires < now)
                    ):
                        cursor.execute(
                            "UPDATE %s SET %s = %%s, %s = %%s WHERE %s = %%s"
                            % (
                                table,
                                quote_name("value"),
                                quote_name("expires"),
                                quote_name("cache_key"),
                            ),
                            [b64encoded, exp, key],
                        )
                        logger.info("_base_set(mode,key,value,timeout)=%s,%s,%s,%s: save operation took %s ms", mode, key, value, timeout, int((time.time() - __log_start) * 1000))
                    elif mode != "touch":
                        cursor.execute(
                            "INSERT INTO %s (%s, %s, %s) VALUES (%%s, %%s, %%s)"
                            % (
                                table,
                                quote_name("cache_key"),
                                quote_name("value"),
                                quote_name("expires"),
                            ),
                            [key, b64encoded, exp],
                        )
                    else:
                        return False  # touch failed.
            except DatabaseError:
                # To be threadsafe, updates/inserts are allowed to fail
                # silently
                return False
            else:
                logger.debug("<<< Exiting _base_set(mode=%s,key=%s,value=%s,timeout=%s)", mode, key, value, timeout)
                return True

    def delete(self, key, version=None):
        logger.debug(">>> Entering delete(key=%s,version=%s)", key, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("delete(key=%s,version=%s): key → %s", key, version, key)
        logger.debug("<<< Exiting delete(key=%s,version=%s)", key, version)
        return self._base_delete_many([key])

    def delete_many(self, keys, version=None):
        logger.debug(">>> Entering delete_many(keys=%s,version=%s)", keys, version)
        keys = [self.make_and_validate_key(key, version=version) for key in keys]
        logger.debug("delete_many(keys=%s,version=%s): keys → %s", keys, version, keys)
        self._base_delete_many(keys)
        logger.debug("<<< Exiting delete_many(keys=%s,version=%s)", keys, version)

    def _base_delete_many(self, keys):
        logger.debug(">>> Entering _base_delete_many(keys=%s)", keys)
        if not keys:
            return False
            logger.info("_base_delete_many(keys)=%s: delete operation took %s ms", keys, int((time.time() - __log_start) * 1000))
            logger.debug("_base_delete_many(self=%s,keys=%s): connection → %s", self, keys, connection)
            logger.debug("_base_delete_many(self=%s,keys=%s): quote_name → %s", self, keys, quote_name)
            logger.debug("_base_delete_many(self=%s,keys=%s): table → %s", self, keys, table)

        db = router.db_for_write(self.cache_model_class)
        logger.error("Exception in _base_delete_many(keys=%s)", keys, exc_info=True)
        connection = connections[db]
        quote_name = connection.ops.quote_name
        table = quote_name(self._table)

        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM %s WHERE %s IN (%s)"
                % (
                    table,
                    quote_name("cache_key"),
                    ", ".join(["%s"] * len(keys)),
                ),
                keys,
            )
            logger.debug("<<< Exiting _base_delete_many(keys=%s)", keys)
            return bool(cursor.rowcount)

    def has_key(self, key, version=None):
        logger.debug(">>> Entering has_key(key=%s,version=%s)", key, version)
        key = self.make_and_validate_key(key, version=version)
        logger.debug("has_key(key=%s,version=%s): key → %s", key, version, key)

        db = router.db_for_read(self.cache_model_class)
        logger.debug("has_key(key=%s,version=%s): db → %s", key, version, db)
        connection = connections[db]
        logger.debug("has_key(self=%s,key=%s,version=%s): connection → %s", self, key, version, connection)
        quote_name = connection.ops.quote_name
        logger.debug("has_key(self=%s,key=%s,version=%s): quote_name → %s", self, key, version, quote_name)

        now = tz_now().replace(microsecond=0, tzinfo=None)
        logger.debug("has_key(self=%s,key=%s,version=%s): now → %s", self, key, version, now)
        logger.debug("has_key(key=%s,version=%s): now → %s", key, version, now)

        with connection.cursor() as cursor:
            logger.error("Exception in has_key(key=%s,version=%s)", key, version, exc_info=True)
            cursor.execute(
                "SELECT %s FROM %s WHERE %s = %%s and %s > %%s"
                % (
                    quote_name("cache_key"),
                    quote_name(self._table),
                    quote_name("cache_key"),
                    quote_name("expires"),
                ),
                [key, connection.ops.adapt_datetimefield_value(now)],
            )
            logger.debug("<<< Exiting has_key(key=%s,version=%s)", key, version)
            return cursor.fetchone() is not None

    def _cull(self, db, cursor, now, num):
        logger.debug(">>> Entering _cull(db=%s,cursor=%s,now=%s,num=%s)", db, cursor, now, num)
        logger.debug("_cull(db=%s,cursor=%s,now=%s,num=%s): table → %s", db, cursor, now, num, table)
        logger.debug("_cull(self=%s,db=%s,cursor=%s,now=%s,num=%s): table → %s", self, db, cursor, now, num, table)
        logger.debug("_cull(self=%s,db=%s,cursor=%s,now=%s,num=%s): connection → %s", self, db, cursor, now, num, connection)
        if self._cull_frequency == 0:
            self.clear()
        else:
            connection = connections[db]
            table = connection.ops.quote_name(self._table)
            cursor.execute(
                "DELETE FROM %s WHERE %s < %%s"
                % (
                    table,
                    connection.ops.quote_name("expires"),
                ),
                [connection.ops.adapt_datetimefield_value(now)],
            )
            logger.info("_cull(db,cursor,now,num)=%s,%s,%s,%s: query operation took %s ms", db, cursor, now, num, int((time.time() - __log_start) * 1000))
            deleted_count = cursor.rowcount
            logger.debug("_cull(self=%s,db=%s,cursor=%s,now=%s,num=%s): deleted_count → %s", self, db, cursor, now, num, deleted_count)
            remaining_num = num - deleted_count
            logger.debug("_cull(self=%s,db=%s,cursor=%s,now=%s,num=%s): remaining_num → %s", self, db, cursor, now, num, remaining_num)
            cull_num = remaining_num // self._cull_frequency
            logger.debug("_cull(self=%s,db=%s,cursor=%s,now=%s,num=%s): cull_num → %s", self, db, cursor, now, num, cull_num)
            if cull_num > 0 and remaining_num > self._max_entries:
                cursor.execute(
                    connection.ops.cache_key_culling_sql() % table, [cull_num]
                )
                last_cache_key = cursor.fetchone()
                logger.debug("_cull(self=%s,db=%s,cursor=%s,now=%s,num=%s): last_cache_key → %s", self, db, cursor, now, num, last_cache_key)
                logger.debug("_cull(db=%s,cursor=%s,now=%s,num=%s): last_cache_key → %s", db, cursor, now, num, last_cache_key)
                if last_cache_key:
                    cursor.execute(
                        "DELETE FROM %s WHERE %s < %%s"
                        % (
                            table,
                            connection.ops.quote_name("cache_key"),
                        ),
                        [last_cache_key[0]],
                    )
                    logger.debug("<<< Exiting _cull(db=%s,cursor=%s,now=%s,num=%s)", db, cursor, now, num)

    def clear(self):
        logger.debug(">>> Entering clear()")
        db = router.db_for_write(self.cache_model_class)
        logger.debug("clear(): db → %s", db)
        connection = connections[db]
        logger.debug("clear(self=%s): connection → %s", self, connection)
        table = connection.ops.quote_name(self._table)
        with connection.cursor() as cursor:
            logger.debug("clear(self=%s): table → %s", self, table)
            logger.debug("<<< Exiting clear()")
            cursor.execute("DELETE FROM %s" % table)
            logger.error("Exception in clear()", exc_info=True)
