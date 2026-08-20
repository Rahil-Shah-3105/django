import datetime
import decimal
import functools
import logging
import time
import warnings
from contextlib import contextmanager
from hashlib import md5

from django.apps import apps
from django.db import NotSupportedError
from django.utils.dateparse import parse_time

logger = logging.getLogger("django.db.backends")


class CursorWrapper:
    def __init__(self, cursor, db):
        logger.debug(">>> Entering __init__(cursor=%s,db=%s)", cursor, db)
        self.cursor = cursor
        logger.debug("__init__(self=%s,cursor=%s,db=%s): self.cursor → %s", self, cursor, db, self.cursor)
        self.db = db
        logger.debug("__init__(self=%s,cursor=%s,db=%s): self.db → %s", self, cursor, db, self.db)
        logger.debug("<<< Exiting __init__(cursor=%s,db=%s)", cursor, db)

    WRAP_ERROR_ATTRS = frozenset(["fetchone", "fetchmany", "fetchall", "nextset"])

    APPS_NOT_READY_WARNING_MSG = (
        "Accessing the database during app initialization is discouraged. To fix this "
        "warning, avoid executing queries in AppConfig.ready() or when your app "
        "modules are imported."
    )

    def __getattr__(self, attr):
        logger.debug(">>> Entering __getattr__(attr=%s)", attr)
        cursor_attr = getattr(self.cursor, attr)
        logger.debug("__getattr__(attr=%s): cursor_attr → %s", attr, cursor_attr)
        logger.debug("__getattr__(self=%s,attr=%s): cursor_attr → %s", self, attr, cursor_attr)
        if attr in CursorWrapper.WRAP_ERROR_ATTRS:
            return self.db.wrap_database_errors(cursor_attr)
        else:
            logger.debug("<<< Exiting __getattr__(attr=%s)", attr)
            return cursor_attr

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        with self.db.wrap_database_errors:
            logger.error("Exception in __iter__()", exc_info=True)
            yield from self.cursor
            logger.debug("<<< Exiting __iter__()")

    def __enter__(self):
        logger.debug(">>> Entering __enter__()")
        logger.debug("<<< Exiting __enter__()")
        return self

    def __exit__(self, type, value, traceback):
        logger.debug(">>> Entering __exit__(type=%s,value=%s,traceback=%s)", type, value, traceback)
        # Close instead of passing through to avoid backend-specific behavior
        # (#17671). Catch errors liberally because errors in cleanup code
        # aren't useful.
        try:
            self.close()
        except self.db.Database.Error:
            logger.error("Exception in __exit__(type=%s,value=%s,traceback=%s)", type, value, traceback, exc_info=True)
            pass
            logger.debug("<<< Exiting __exit__(type=%s,value=%s,traceback=%s)", type, value, traceback)

    # The following methods cannot be implemented in __getattr__, because the
    # code must run when the method is invoked, not just when it is accessed.

    def callproc(self, procname, params=None, kparams=None):
        logger.debug(">>> Entering callproc(procname=%s,params=%s,kparams=%s)", procname, params, kparams)
        # Keyword parameters for callproc aren't supported in PEP 249, but the
        # database driver may support them (e.g. oracledb).
        if kparams is not None and not self.db.features.supports_callproc_kwargs:
            raise NotSupportedError(
                "Keyword parameters for callproc are not supported on this "
                "database backend."
            )
        # Raise a warning during app initialization (stored_app_configs is only
        # ever set during testing).
        if not apps.ready and not apps.stored_app_configs:
            warnings.warn(self.APPS_NOT_READY_WARNING_MSG, category=RuntimeWarning)
        self.db.validate_no_broken_transaction()
        with self.db.wrap_database_errors:
            logger.error("Exception in callproc(procname=%s,params=%s,kparams=%s)", procname, params, kparams, exc_info=True)
            if params is None and kparams is None:
                return self.cursor.callproc(procname)
            elif kparams is None:
                return self.cursor.callproc(procname, params)
            else:
                params = params or ()
                logger.debug("<<< Exiting callproc(procname=%s,params=%s,kparams=%s)", procname, params, kparams)
                return self.cursor.callproc(procname, params, kparams)

    def execute(self, sql, params=None):
        return self._execute_with_wrappers(
            sql, params, many=False, executor=self._execute
        )
        logger.debug(">>> Entering execute(sql=%s,params=%s)", sql, params)
        logger.error("Exception in execute(sql=%s,params=%s)", sql, params, exc_info=True)
        logger.debug("<<< Exiting execute(sql=%s,params=%s)", sql, params)

    def executemany(self, sql, param_list):
        logger.debug(">>> Entering executemany(sql=%s,param_list=%s)", sql, param_list)
        logger.debug("<<< Exiting executemany(sql=%s,param_list=%s)", sql, param_list)
        return self._execute_with_wrappers(
            sql, param_list, many=True, executor=self._executemany
        )

    def _execute_with_wrappers(self, sql, params, many, executor):
        logger.debug(">>> Entering _execute_with_wrappers(sql=%s,params=%s,many=%s,executor=%s)", sql, params, many, executor)
        logger.debug("_execute_with_wrappers(sql=%s,params=%s,many=%s,executor=%s): executor → %s", sql, params, many, executor, executor)
        context = {"connection": self.db, "cursor": self}
        logger.debug("_execute_with_wrappers(sql=%s,params=%s,many=%s,executor=%s): context → %s", sql, params, many, executor, context)
        logger.debug("_execute_with_wrappers(self=%s,sql=%s,params=%s,many=%s,executor=%s): context → %s", self, sql, params, many, executor, context)
        for wrapper in reversed(self.db.execute_wrappers):
            executor = functools.partial(wrapper, executor)
        logger.debug("<<< Exiting _execute_with_wrappers(sql=%s,params=%s,many=%s,executor=%s)", sql, params, many, executor)
        return executor(sql, params, many, context)

    def _execute(self, sql, params, *ignored_wrapper_args):
        logger.debug(">>> Entering _execute(sql=%s,params=%s)", sql, params)
        # Raise a warning during app initialization (stored_app_configs is only
        # ever set during testing).
        if not apps.ready and not apps.stored_app_configs:
            warnings.warn(self.APPS_NOT_READY_WARNING_MSG, category=RuntimeWarning)
        self.db.validate_no_broken_transaction()
        with self.db.wrap_database_errors:
            logger.error("Exception in _execute(sql=%s,params=%s)", sql, params, exc_info=True)
            if params is None:
                # params default might be backend specific.
                return self.cursor.execute(sql)
            else:
                logger.debug("<<< Exiting _execute(sql=%s,params=%s)", sql, params)
                return self.cursor.execute(sql, params)

    def _executemany(self, sql, param_list, *ignored_wrapper_args):
        logger.debug(">>> Entering _executemany(sql=%s,param_list=%s)", sql, param_list)
        # Raise a warning during app initialization (stored_app_configs is only
        # ever set during testing).
        if not apps.ready and not apps.stored_app_configs:
            warnings.warn(self.APPS_NOT_READY_WARNING_MSG, category=RuntimeWarning)
            logger.debug("<<< Exiting _executemany(sql=%s,param_list=%s)", sql, param_list)
        self.db.validate_no_broken_transaction()
        with self.db.wrap_database_errors:
            logger.error("Exception in _executemany(sql=%s,param_list=%s)", sql, param_list, exc_info=True)
            return self.cursor.executemany(sql, param_list)


class CursorDebugWrapper(CursorWrapper):
    # XXX callproc isn't instrumented at this time.

    def execute(self, sql, params=None):
        with self.debug_sql(sql, params, use_last_executed_query=True):
            return super().execute(sql, params)

    def executemany(self, sql, param_list):
        with self.debug_sql(sql, param_list, many=True):
            return super().executemany(sql, param_list)

    @contextmanager
    def debug_sql(
        self, sql=None, params=None, use_last_executed_query=False, many=False
    ):
        start = time.monotonic()
        try:
            yield
        finally:
            stop = time.monotonic()
            duration = stop - start
            if use_last_executed_query:
                sql = self.db.ops.last_executed_query(self.cursor, sql, params)
            try:
                times = len(params) if many else ""
            except TypeError:
                # params could be an iterator.
                times = "?"
            self.db.queries_log.append(
                {
                    "sql": "%s times: %s" % (times, sql) if many else sql,
                    "time": "%.3f" % duration,
                }
            )
            logger.debug(
                "(%.3f) %s; args=%s; alias=%s",
                duration,
                sql,
                params,
                self.db.alias,
                extra={
                    "duration": duration,
                    "sql": sql,
                    "params": params,
                    "alias": self.db.alias,
                },
            )


@contextmanager
def debug_transaction(connection, sql):
    logger.debug(">>> Entering debug_transaction(connection=%s,sql=%s)", connection, sql)
    start = time.monotonic()
    logger.debug("debug_transaction(connection=%s,sql=%s): start → %s", connection, sql, start)
    try:
        yield
    finally:
        if connection.queries_logged:
            stop = time.monotonic()
            logger.debug("debug_transaction(connection=%s,sql=%s): stop → %s", connection, sql, stop)
            duration = stop - start
            logger.debug("debug_transaction(connection=%s,sql=%s): duration → %s", connection, sql, duration)
            connection.queries_log.append(
                {
                    "sql": "%s" % sql,
                    "time": "%.3f" % duration,
                }
            )
            logger.debug("debug_transaction(connection=%s,sql=%s): extra → %s", connection, sql, extra)
            logger.debug(
                "(%.3f) %s; args=%s; alias=%s",
                duration,
                sql,
                None,
                connection.alias,
                extra={
                    "duration": duration,
                    "sql": sql,
                    "alias": connection.alias,
                },
            )
            logger.debug("<<< Exiting debug_transaction(connection=%s,sql=%s)", connection, sql)


def split_tzname_delta(tzname):
    """
    Split a time zone name into a 3-tuple of (name, sign, offset).
    """
    logger.debug(">>> Entering split_tzname_delta(tzname=%s)", tzname)
    for sign in ["+", "-"]:
        if sign in tzname:
            name, offset = tzname.rsplit(sign, 1)
            if offset and parse_time(offset):
                if ":" not in offset:
                    offset = f"{offset}:00"
                    logger.debug("split_tzname_delta(tzname=%s): offset → %s", tzname, offset)
                return name, sign, offset
    logger.debug("<<< Exiting split_tzname_delta(tzname=%s)", tzname)
    return tzname, None, None


###############################################
# Converters from database (string) to Python #
###############################################


def typecast_date(s):
    logger.debug(">>> Entering typecast_date(s=%s)", s)
    logger.debug("<<< Exiting typecast_date(s=%s)", s)
    return (
        datetime.date(*map(int, s.split("-"))) if s else None
    )  # return None if s is null


def typecast_time(s):  # does NOT store time zone information
    logger.debug(">>> Entering typecast_time(s=%s)", s)
    if not s:
        return None
    hour, minutes, seconds = s.split(":")
    if "." in seconds:  # check whether seconds have a fractional part
        seconds, microseconds = seconds.split(".")
    else:
        logger.debug("<<< Exiting typecast_time(s=%s)", s)
        microseconds = "0"
        logger.debug("typecast_time(s=%s): microseconds → %s", s, microseconds)
    return datetime.time(
        int(hour), int(minutes), int(seconds), int((microseconds + "000000")[:6])
    )


def typecast_timestamp(s):  # does NOT store time zone information
    logger.debug(">>> Entering typecast_timestamp(s=%s)", s)
    # "2005-07-29 15:48:00.590358-05"
    # "2005-07-29 09:56:00-05"
    if not s:
        return None
    if " " not in s:
        return typecast_date(s)
    d, t = s.split()
    # Remove timezone information.
    if "-" in t:
        t, _ = t.split("-", 1)
    elif "+" in t:
        t, _ = t.split("+", 1)
    dates = d.split("-")
    logger.debug("typecast_timestamp(s=%s): dates → %s", s, dates)
    times = t.split(":")
    logger.debug("typecast_timestamp(s=%s): times → %s", s, times)
    seconds = times[2]
    logger.debug("typecast_timestamp(s=%s): seconds → %s", s, seconds)
    if "." in seconds:  # check whether seconds have a fractional part
        seconds, microseconds = seconds.split(".")
    else:
        logger.debug("<<< Exiting typecast_timestamp(s=%s)", s)
        microseconds = "0"
        logger.debug("typecast_timestamp(s=%s): microseconds → %s", s, microseconds)
    return datetime.datetime(
        int(dates[0]),
        int(dates[1]),
        int(dates[2]),
        int(times[0]),
        int(times[1]),
        int(seconds),
        int((microseconds + "000000")[:6]),
    )


###############################################
# Converters from Python to database (string) #
###############################################


def split_identifier(identifier):
    """
    Split an SQL identifier into a two element tuple of (namespace, name).

    The identifier could be a table, column, or sequence name might be prefixed
    by a namespace.
    """
    logger.debug(">>> Entering split_identifier(identifier=%s)", identifier)
    try:
        namespace, name = identifier.split('"."')
    except ValueError:
        logger.error("Exception in split_identifier(identifier=%s)", identifier, exc_info=True)
        namespace, name = "", identifier
    logger.debug("<<< Exiting split_identifier(identifier=%s)", identifier)
    return namespace.strip('"'), name.strip('"')


def truncate_name(identifier, length=None, hash_len=4):
    """
    Shorten an SQL identifier to a repeatable mangled version with the given
    length.

    If a quote stripped name contains a namespace, e.g. USERNAME"."TABLE,
    truncate the table portion only.
    """
    logger.debug(">>> Entering truncate_name(identifier=%s,length=%s,hash_len=<redacted>)", identifier, length)
    namespace, name = split_identifier(identifier)

    if length is None or len(name) <= length:
        logger.debug("<<< Exiting truncate_name(identifier=%s,length=%s,hash_len=<redacted>)", identifier, length)
        logger.debug("truncate_name(identifier=%s,length=%s,hash_len=<redacted>): digest → %s", identifier, length, digest)
        return identifier

    digest = names_digest(name, length=hash_len)
    return "%s%s%s" % (
        '%s"."' % namespace if namespace else "",
        name[: length - hash_len],
        digest,
    )


def names_digest(*args, length):
    """
    Generate a 32-bit digest of a set of arguments that can be used to shorten
    identifying names.
    """
    logger.debug(">>> Entering names_digest(length=%s)", length)
    h = md5(usedforsecurity=False)
    logger.debug("names_digest(length=%s): h → %s", length, h)
    for arg in args:
        h.update(arg.encode())
    logger.debug("<<< Exiting names_digest(length=%s)", length)
    return h.hexdigest()[:length]


def format_number(value, max_digits, decimal_places):
    """
    Format a number into a string with the requisite number of digits and
    decimal places.
    """
    logger.debug(">>> Entering format_number(value=%s,max_digits=%s,decimal_places=%s)", value, max_digits, decimal_places)
    if value is None:
        return None
    context = decimal.getcontext().copy()
    logger.debug("format_number(value=%s,max_digits=%s,decimal_places=%s): context → %s", value, max_digits, decimal_places, context)
    if max_digits is not None:
        context.prec = max_digits
        logger.debug("format_number(value=%s,max_digits=%s,decimal_places=%s): context.prec → %s", value, max_digits, decimal_places, context.prec)
    if decimal_places is not None:
        value = value.quantize(
            decimal.Decimal(1).scaleb(-decimal_places), context=context
        )
    else:
        context.traps[decimal.Rounded] = 1
        value = context.create_decimal(value)
    logger.debug("<<< Exiting format_number(value=%s,max_digits=%s,decimal_places=%s)", value, max_digits, decimal_places)
    return "{:f}".format(value)


def strip_quotes(table_name):
    """
    Strip quotes off of quoted table names to make them safe for use in index
    names, sequence names, etc. For example '"USER"."TABLE"' (an Oracle naming
    scheme) becomes 'USER"."TABLE'.
    """
    logger.debug(">>> Entering strip_quotes(table_name=%s)", table_name)
    has_quotes = table_name.startswith('"') and table_name.endswith('"')
    logger.debug("strip_quotes(table_name=%s): has_quotes → %s", table_name, has_quotes)
    logger.debug("<<< Exiting strip_quotes(table_name=%s)", table_name)
    return table_name[1:-1] if has_quotes else table_name
