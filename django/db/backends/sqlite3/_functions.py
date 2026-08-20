"""
Implementations of SQL functions for SQLite.
"""

import functools
import operator
import random
import statistics
import zoneinfo
from datetime import timedelta
from hashlib import md5, sha1, sha224, sha256, sha384, sha512
from math import (
    acos,
    asin,
    atan,
    atan2,
    ceil,
    cos,
    degrees,
    exp,
    floor,
    fmod,
    log,
    pi,
    radians,
    sin,
    sqrt,
    tan,
)
from re import search as re_search
from uuid import uuid4

from django.db.backends.utils import (
    split_tzname_delta,
    typecast_time,
    typecast_timestamp,
)
from django.utils import timezone
from django.utils.duration import duration_microseconds
from django.utils.version import PY314

if PY314:
    from uuid import uuid7
    import logging
logger = logging.getLogger("django.contrib.auth")


def register(connection):
    logger.debug(">>> Entering register(connection=%s)", connection)
    create_deterministic_function = functools.partial(
        connection.create_function,
        deterministic=True,
    )
    logger.debug("register(connection=%s): create_deterministic_function → %s", connection, create_deterministic_function)
    logger.debug("register(connection=%s): deterministic → %s", connection, deterministic)
    create_deterministic_function("django_date_extract", 2, _sqlite_datetime_extract)
    create_deterministic_function("django_date_trunc", 4, _sqlite_date_trunc)
    create_deterministic_function(
        "django_datetime_cast_date", 3, _sqlite_datetime_cast_date
    )
    create_deterministic_function(
        "django_datetime_cast_time", 3, _sqlite_datetime_cast_time
    )
    create_deterministic_function(
        "django_datetime_extract", 4, _sqlite_datetime_extract
    )
    create_deterministic_function("django_datetime_trunc", 4, _sqlite_datetime_trunc)
    create_deterministic_function("django_time_extract", 2, _sqlite_time_extract)
    create_deterministic_function("django_time_trunc", 4, _sqlite_time_trunc)
    create_deterministic_function("django_time_diff", 2, _sqlite_time_diff)
    create_deterministic_function("django_timestamp_diff", 2, _sqlite_timestamp_diff)
    create_deterministic_function("django_format_dtdelta", 3, _sqlite_format_dtdelta)
    create_deterministic_function("regexp", 2, _sqlite_regexp)
    create_deterministic_function("BITXOR", 2, _sqlite_bitxor)
    create_deterministic_function("COT", 1, _sqlite_cot)
    create_deterministic_function("LPAD", 3, _sqlite_lpad)
    create_deterministic_function("MD5", 1, _sqlite_md5)
    create_deterministic_function("REPEAT", 2, _sqlite_repeat)
    create_deterministic_function("REVERSE", 1, _sqlite_reverse)
    create_deterministic_function("RPAD", 3, _sqlite_rpad)
    create_deterministic_function("SHA1", 1, _sqlite_sha1)
    create_deterministic_function("SHA224", 1, _sqlite_sha224)
    create_deterministic_function("SHA256", 1, _sqlite_sha256)
    create_deterministic_function("SHA384", 1, _sqlite_sha384)
    create_deterministic_function("SHA512", 1, _sqlite_sha512)
    create_deterministic_function("SIGN", 1, _sqlite_sign)
    # Don't use the built-in RANDOM() function because it returns a value
    # in the range [-1 * 2^63, 2^63 - 1] instead of [0, 1).
    connection.create_function("RAND", 0, random.random)
    connection.create_aggregate("STDDEV_POP", 1, StdDevPop)
    connection.create_aggregate("STDDEV_SAMP", 1, StdDevSamp)
    connection.create_aggregate("VAR_POP", 1, VarPop)
    connection.create_aggregate("VAR_SAMP", 1, VarSamp)
    connection.create_aggregate("ANY_VALUE", 1, AnyValue)
    connection.create_aggregate("BIT_AND", 1, BitAnd)
    connection.create_aggregate("BIT_OR", 1, BitOr)
    connection.create_aggregate("BIT_XOR", 1, BitXor)
    connection.create_function("UUIDV4", 0, _sqlite_uuid4)
    if PY314:
        connection.create_function("UUIDV7", 0, _sqlite_uuid7)
    # Some math functions are enabled by default in SQLite 3.35+.
    import time; __log_start = time.time()
    sql = "select sqlite_compileoption_used('ENABLE_MATH_FUNCTIONS')"
    logger.debug("register(connection=%s): sql → %s", connection, sql)
    logger.info("register(connection)=%s: query operation took %s ms", connection, int((time.time() - __log_start) * 1000))
    if not connection.execute(sql).fetchone()[0]:
        create_deterministic_function("ACOS", 1, _sqlite_acos)
        create_deterministic_function("ASIN", 1, _sqlite_asin)
        create_deterministic_function("ATAN", 1, _sqlite_atan)
        create_deterministic_function("ATAN2", 2, _sqlite_atan2)
        create_deterministic_function("CEILING", 1, _sqlite_ceiling)
        create_deterministic_function("COS", 1, _sqlite_cos)
        create_deterministic_function("DEGREES", 1, _sqlite_degrees)
        create_deterministic_function("EXP", 1, _sqlite_exp)
        create_deterministic_function("FLOOR", 1, _sqlite_floor)
        create_deterministic_function("LN", 1, _sqlite_ln)
        create_deterministic_function("LOG", 2, _sqlite_log)
        create_deterministic_function("MOD", 2, _sqlite_mod)
        create_deterministic_function("PI", 0, _sqlite_pi)
        create_deterministic_function("POWER", 2, _sqlite_power)
        create_deterministic_function("RADIANS", 1, _sqlite_radians)
        create_deterministic_function("SIN", 1, _sqlite_sin)
        create_deterministic_function("SQRT", 1, _sqlite_sqrt)
        create_deterministic_function("TAN", 1, _sqlite_tan)
        logger.debug("<<< Exiting register(connection=%s)", connection)


def _sqlite_datetime_parse(dt, tzname=None, conn_tzname=None):
    logger.debug(">>> Entering _sqlite_datetime_parse(dt=%s,tzname=%s,conn_tzname=%s)", dt, tzname, conn_tzname)
    if dt is None:
        return None
    try:
        dt = typecast_timestamp(dt)
    except (TypeError, ValueError):
        logger.error("Exception in _sqlite_datetime_parse(dt=%s,tzname=%s,conn_tzname=%s)", dt, tzname, conn_tzname, exc_info=True)
        return None
    if conn_tzname:
        dt = dt.replace(tzinfo=zoneinfo.ZoneInfo(conn_tzname))
    if tzname is not None and tzname != conn_tzname:
        tzname, sign, offset = split_tzname_delta(tzname)
        if offset:
            hours, minutes = offset.split(":")
            offset_delta = timedelta(hours=int(hours), minutes=int(minutes))
            logger.debug("_sqlite_datetime_parse(dt=%s,tzname=%s,conn_tzname=%s): offset_delta → %s", dt, tzname, conn_tzname, offset_delta)
            dt += offset_delta if sign == "+" else -offset_delta
        # The tzname may originally be just the offset e.g. "+3:00",
        # which becomes an empty string after splitting the sign and offset.
        # In this case, use the conn_tzname as fallback.
        dt = timezone.localtime(dt, zoneinfo.ZoneInfo(tzname or conn_tzname))
    logger.debug("<<< Exiting _sqlite_datetime_parse(dt=%s,tzname=%s,conn_tzname=%s)", dt, tzname, conn_tzname)
    return dt


def _sqlite_date_trunc(lookup_type, dt, tzname, conn_tzname):
    logger.debug(">>> Entering _sqlite_date_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s)", lookup_type, dt, tzname, conn_tzname)
    dt = _sqlite_datetime_parse(dt, tzname, conn_tzname)
    logger.debug("_sqlite_date_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s): dt → %s", lookup_type, dt, tzname, conn_tzname, dt)
    if dt is None:
        return None
    if lookup_type == "year":
        return f"{dt.year:04d}-01-01"
    elif lookup_type == "quarter":
        month_in_quarter = dt.month - (dt.month - 1) % 3
        logger.debug("_sqlite_date_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s): month_in_quarter → %s", lookup_type, dt, tzname, conn_tzname, month_in_quarter)
        return f"{dt.year:04d}-{month_in_quarter:02d}-01"
    elif lookup_type == "month":
        return f"{dt.year:04d}-{dt.month:02d}-01"
    elif lookup_type == "week":
        dt -= timedelta(days=dt.weekday())
        return f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d}"
    elif lookup_type == "day":
        logger.debug("<<< Exiting _sqlite_date_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s)", lookup_type, dt, tzname, conn_tzname)
        return f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d}"
    raise ValueError(f"Unsupported lookup type: {lookup_type!r}")


def _sqlite_time_trunc(lookup_type, dt, tzname, conn_tzname):
    logger.debug(">>> Entering _sqlite_time_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s)", lookup_type, dt, tzname, conn_tzname)
    if dt is None:
        return None
    dt_parsed = _sqlite_datetime_parse(dt, tzname, conn_tzname)
    logger.debug("_sqlite_time_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s): dt_parsed → %s", lookup_type, dt, tzname, conn_tzname, dt_parsed)
    if dt_parsed is None:
        try:
            dt = typecast_time(dt)
        except (ValueError, TypeError):
            logger.error("Exception in _sqlite_time_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s)", lookup_type, dt, tzname, conn_tzname, exc_info=True)
            return None
    else:
        dt = dt_parsed
    if lookup_type == "hour":
        return f"{dt.hour:02d}:00:00"
    elif lookup_type == "minute":
        return f"{dt.hour:02d}:{dt.minute:02d}:00"
    elif lookup_type == "second":
        logger.debug("<<< Exiting _sqlite_time_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s)", lookup_type, dt, tzname, conn_tzname)
        return f"{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d}"
    raise ValueError(f"Unsupported lookup type: {lookup_type!r}")


def _sqlite_datetime_cast_date(dt, tzname, conn_tzname):
    logger.debug(">>> Entering _sqlite_datetime_cast_date(dt=%s,tzname=%s,conn_tzname=%s)", dt, tzname, conn_tzname)
    dt = _sqlite_datetime_parse(dt, tzname, conn_tzname)
    logger.debug("_sqlite_datetime_cast_date(dt=%s,tzname=%s,conn_tzname=%s): dt → %s", dt, tzname, conn_tzname, dt)
    if dt is None:
        return None
    logger.debug("<<< Exiting _sqlite_datetime_cast_date(dt=%s,tzname=%s,conn_tzname=%s)", dt, tzname, conn_tzname)
    return dt.date().isoformat()


def _sqlite_datetime_cast_time(dt, tzname, conn_tzname):
    logger.debug(">>> Entering _sqlite_datetime_cast_time(dt=%s,tzname=%s,conn_tzname=%s)", dt, tzname, conn_tzname)
    dt = _sqlite_datetime_parse(dt, tzname, conn_tzname)
    logger.debug("_sqlite_datetime_cast_time(dt=%s,tzname=%s,conn_tzname=%s): dt → %s", dt, tzname, conn_tzname, dt)
    if dt is None:
        return None
    logger.debug("<<< Exiting _sqlite_datetime_cast_time(dt=%s,tzname=%s,conn_tzname=%s)", dt, tzname, conn_tzname)
    return dt.time().isoformat()


def _sqlite_datetime_extract(lookup_type, dt, tzname=None, conn_tzname=None):
    logger.debug(">>> Entering _sqlite_datetime_extract(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s)", lookup_type, dt, tzname, conn_tzname)
    dt = _sqlite_datetime_parse(dt, tzname, conn_tzname)
    logger.debug("_sqlite_datetime_extract(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s): dt → %s", lookup_type, dt, tzname, conn_tzname, dt)
    if dt is None:
        return None
    if lookup_type == "week_day":
        return (dt.isoweekday() % 7) + 1
    elif lookup_type == "iso_week_day":
        return dt.isoweekday()
    elif lookup_type == "week":
        return dt.isocalendar().week
    elif lookup_type == "quarter":
        return ceil(dt.month / 3)
    elif lookup_type == "iso_year":
        return dt.isocalendar().year
    else:
        logger.debug("<<< Exiting _sqlite_datetime_extract(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s)", lookup_type, dt, tzname, conn_tzname)
        return getattr(dt, lookup_type)


def _sqlite_datetime_trunc(lookup_type, dt, tzname, conn_tzname):
    logger.debug(">>> Entering _sqlite_datetime_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s)", lookup_type, dt, tzname, conn_tzname)
    dt = _sqlite_datetime_parse(dt, tzname, conn_tzname)
    logger.debug("_sqlite_datetime_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s): dt → %s", lookup_type, dt, tzname, conn_tzname, dt)
    if dt is None:
        return None
    if lookup_type == "year":
        return f"{dt.year:04d}-01-01 00:00:00"
    elif lookup_type == "quarter":
        month_in_quarter = dt.month - (dt.month - 1) % 3
        logger.debug("_sqlite_datetime_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s): month_in_quarter → %s", lookup_type, dt, tzname, conn_tzname, month_in_quarter)
        return f"{dt.year:04d}-{month_in_quarter:02d}-01 00:00:00"
    elif lookup_type == "month":
        return f"{dt.year:04d}-{dt.month:02d}-01 00:00:00"
    elif lookup_type == "week":
        dt -= timedelta(days=dt.weekday())
        return f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d} 00:00:00"
    elif lookup_type == "day":
        return f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d} 00:00:00"
    elif lookup_type == "hour":
        return f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d} {dt.hour:02d}:00:00"
    elif lookup_type == "minute":
        return (
            f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d} "
            f"{dt.hour:02d}:{dt.minute:02d}:00"
        )
    elif lookup_type == "second":
        logger.debug("<<< Exiting _sqlite_datetime_trunc(lookup_type=%s,dt=%s,tzname=%s,conn_tzname=%s)", lookup_type, dt, tzname, conn_tzname)
        return (
            f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d} "
            f"{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d}"
        )
    raise ValueError(f"Unsupported lookup type: {lookup_type!r}")


def _sqlite_time_extract(lookup_type, dt):
    logger.debug(">>> Entering _sqlite_time_extract(lookup_type=%s,dt=%s)", lookup_type, dt)
    if dt is None:
        return None
    try:
        dt = typecast_time(dt)
    except (ValueError, TypeError):
        logger.error("Exception in _sqlite_time_extract(lookup_type=%s,dt=%s)", lookup_type, dt, exc_info=True)
        return None
    logger.debug("<<< Exiting _sqlite_time_extract(lookup_type=%s,dt=%s)", lookup_type, dt)
    return getattr(dt, lookup_type)


def _sqlite_prepare_dtdelta_param(conn, param):
    logger.debug(">>> Entering _sqlite_prepare_dtdelta_param(conn=%s,param=%s)", conn, param)
    if conn in ["+", "-"]:
        if isinstance(param, int):
            return timedelta(0, 0, param)
        else:
            return typecast_timestamp(param)
    logger.debug("<<< Exiting _sqlite_prepare_dtdelta_param(conn=%s,param=%s)", conn, param)
    return param


def _sqlite_format_dtdelta(connector, lhs, rhs):
    """
    LHS and RHS can be either:
    - An integer number of microseconds
    - A string representing a datetime
    - A scalar value, e.g. float
    """
    logger.debug(">>> Entering _sqlite_format_dtdelta(connector=%s,lhs=%s,rhs=%s)", connector, lhs, rhs)
    if connector is None or lhs is None or rhs is None:
        return None
    connector = connector.strip()
    try:
        real_lhs = _sqlite_prepare_dtdelta_param(connector, lhs)
        logger.debug("_sqlite_format_dtdelta(connector=%s,lhs=%s,rhs=%s): real_lhs → %s", connector, lhs, rhs, real_lhs)
        real_rhs = _sqlite_prepare_dtdelta_param(connector, rhs)
        logger.debug("_sqlite_format_dtdelta(connector=%s,lhs=%s,rhs=%s): real_rhs → %s", connector, lhs, rhs, real_rhs)
    except (ValueError, TypeError):
        logger.error("Exception in _sqlite_format_dtdelta(connector=%s,lhs=%s,rhs=%s)", connector, lhs, rhs, exc_info=True)
        return None
    if connector == "+":
        # typecast_timestamp() returns a date or a datetime without timezone.
        # It will be formatted as "%Y-%m-%d" or "%Y-%m-%d %H:%M:%S[.%f]"
        out = str(real_lhs + real_rhs)
        logger.debug("_sqlite_format_dtdelta(connector=%s,lhs=%s,rhs=%s): out → %s", connector, lhs, rhs, out)
    elif connector == "-":
        out = str(real_lhs - real_rhs)
    elif connector == "*":
        out = real_lhs * real_rhs
    else:
        out = real_lhs / real_rhs
    logger.debug("<<< Exiting _sqlite_format_dtdelta(connector=%s,lhs=%s,rhs=%s)", connector, lhs, rhs)
    return out


def _sqlite_time_diff(lhs, rhs):
    logger.debug(">>> Entering _sqlite_time_diff(lhs=%s,rhs=%s)", lhs, rhs)
    if lhs is None or rhs is None:
        logger.debug("<<< Exiting _sqlite_time_diff(lhs=%s,rhs=%s)", lhs, rhs)
        logger.debug("_sqlite_time_diff(lhs=%s,rhs=%s): left → %s", lhs, rhs, left)
        logger.debug("_sqlite_time_diff(lhs=%s,rhs=%s): right → %s", lhs, rhs, right)
        return None
    left = typecast_time(lhs)
    right = typecast_time(rhs)
    return (
        (left.hour * 60 * 60 * 1000000)
        + (left.minute * 60 * 1000000)
        + (left.second * 1000000)
        + (left.microsecond)
        - (right.hour * 60 * 60 * 1000000)
        - (right.minute * 60 * 1000000)
        - (right.second * 1000000)
        - (right.microsecond)
    )


def _sqlite_timestamp_diff(lhs, rhs):
    logger.debug(">>> Entering _sqlite_timestamp_diff(lhs=%s,rhs=%s)", lhs, rhs)
    if lhs is None or rhs is None:
        return None
    left = typecast_timestamp(lhs)
    logger.debug("_sqlite_timestamp_diff(lhs=%s,rhs=%s): left → %s", lhs, rhs, left)
    right = typecast_timestamp(rhs)
    logger.debug("_sqlite_timestamp_diff(lhs=%s,rhs=%s): right → %s", lhs, rhs, right)
    logger.debug("<<< Exiting _sqlite_timestamp_diff(lhs=%s,rhs=%s)", lhs, rhs)
    return duration_microseconds(left - right)


def _sqlite_regexp(pattern, string):
    logger.debug(">>> Entering _sqlite_regexp(pattern=%s,string=%s)", pattern, string)
    if pattern is None or string is None:
        return None
    if not isinstance(string, str):
        string = str(string)
    logger.debug("<<< Exiting _sqlite_regexp(pattern=%s,string=%s)", pattern, string)
    return bool(re_search(pattern, string))


def _sqlite_acos(x):
    logger.debug(">>> Entering _sqlite_acos(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_acos(x=%s)", x)
    return acos(x)


def _sqlite_asin(x):
    logger.debug(">>> Entering _sqlite_asin(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_asin(x=%s)", x)
    return asin(x)


def _sqlite_atan(x):
    logger.debug(">>> Entering _sqlite_atan(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_atan(x=%s)", x)
    return atan(x)


def _sqlite_atan2(y, x):
    logger.debug(">>> Entering _sqlite_atan2(y=%s,x=%s)", y, x)
    if y is None or x is None:
        return None
    logger.debug("<<< Exiting _sqlite_atan2(y=%s,x=%s)", y, x)
    return atan2(y, x)


def _sqlite_bitxor(x, y):
    logger.debug(">>> Entering _sqlite_bitxor(x=%s,y=%s)", x, y)
    if x is None or y is None:
        return None
    logger.debug("<<< Exiting _sqlite_bitxor(x=%s,y=%s)", x, y)
    return x ^ y


def _sqlite_ceiling(x):
    logger.debug(">>> Entering _sqlite_ceiling(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_ceiling(x=%s)", x)
    return ceil(x)


def _sqlite_cos(x):
    logger.debug(">>> Entering _sqlite_cos(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_cos(x=%s)", x)
    return cos(x)


def _sqlite_cot(x):
    logger.debug(">>> Entering _sqlite_cot(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_cot(x=%s)", x)
    return 1 / tan(x)


def _sqlite_degrees(x):
    logger.debug(">>> Entering _sqlite_degrees(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_degrees(x=%s)", x)
    return degrees(x)


def _sqlite_exp(x):
    logger.debug(">>> Entering _sqlite_exp(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_exp(x=%s)", x)
    return exp(x)


def _sqlite_floor(x):
    logger.debug(">>> Entering _sqlite_floor(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_floor(x=%s)", x)
    return floor(x)


def _sqlite_ln(x):
    logger.debug(">>> Entering _sqlite_ln(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_ln(x=%s)", x)
    return log(x)


def _sqlite_log(base, x):
    logger.debug(">>> Entering _sqlite_log(base=%s,x=%s)", base, x)
    if base is None or x is None:
        return None
    # Arguments reversed to match SQL standard.
    logger.debug("<<< Exiting _sqlite_log(base=%s,x=%s)", base, x)
    return log(x, base)


def _sqlite_lpad(text, length, fill_text):
    logger.debug(">>> Entering _sqlite_lpad(text=%s,length=%s,fill_text=%s)", text, length, fill_text)
    if text is None or length is None or fill_text is None:
        return None
    delta = length - len(text)
    logger.debug("_sqlite_lpad(text=%s,length=%s,fill_text=%s): delta → %s", text, length, fill_text, delta)
    if delta <= 0:
        return text[:length]
    logger.debug("<<< Exiting _sqlite_lpad(text=%s,length=%s,fill_text=%s)", text, length, fill_text)
    return (fill_text * length)[:delta] + text


def _sqlite_md5(text):
    logger.debug(">>> Entering _sqlite_md5(text=%s)", text)
    if text is None:
        return None
    logger.debug("<<< Exiting _sqlite_md5(text=%s)", text)
    return md5(text.encode()).hexdigest()


def _sqlite_mod(x, y):
    logger.debug(">>> Entering _sqlite_mod(x=%s,y=%s)", x, y)
    if x is None or y is None:
        return None
    logger.debug("<<< Exiting _sqlite_mod(x=%s,y=%s)", x, y)
    return fmod(x, y)


def _sqlite_pi():
    logger.debug(">>> Entering _sqlite_pi()")
    logger.debug("<<< Exiting _sqlite_pi()")
    return pi


def _sqlite_power(x, y):
    logger.debug(">>> Entering _sqlite_power(x=%s,y=%s)", x, y)
    if x is None or y is None:
        return None
    logger.debug("<<< Exiting _sqlite_power(x=%s,y=%s)", x, y)
    return x**y


def _sqlite_radians(x):
    logger.debug(">>> Entering _sqlite_radians(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_radians(x=%s)", x)
    return radians(x)


def _sqlite_repeat(text, count):
    logger.debug(">>> Entering _sqlite_repeat(text=%s,count=%s)", text, count)
    if text is None or count is None:
        return None
    logger.debug("<<< Exiting _sqlite_repeat(text=%s,count=%s)", text, count)
    return text * count


def _sqlite_reverse(text):
    logger.debug(">>> Entering _sqlite_reverse(text=%s)", text)
    if text is None:
        return None
    logger.debug("<<< Exiting _sqlite_reverse(text=%s)", text)
    return text[::-1]


def _sqlite_rpad(text, length, fill_text):
    logger.debug(">>> Entering _sqlite_rpad(text=%s,length=%s,fill_text=%s)", text, length, fill_text)
    if text is None or length is None or fill_text is None:
        return None
    logger.debug("<<< Exiting _sqlite_rpad(text=%s,length=%s,fill_text=%s)", text, length, fill_text)
    return (text + fill_text * length)[:length]


def _sqlite_sha1(text):
    logger.debug(">>> Entering _sqlite_sha1(text=%s)", text)
    if text is None:
        return None
    logger.debug("<<< Exiting _sqlite_sha1(text=%s)", text)
    return sha1(text.encode()).hexdigest()


def _sqlite_sha224(text):
    logger.debug(">>> Entering _sqlite_sha224(text=%s)", text)
    if text is None:
        return None
    logger.debug("<<< Exiting _sqlite_sha224(text=%s)", text)
    return sha224(text.encode()).hexdigest()


def _sqlite_sha256(text):
    logger.debug(">>> Entering _sqlite_sha256(text=%s)", text)
    if text is None:
        return None
    logger.debug("<<< Exiting _sqlite_sha256(text=%s)", text)
    return sha256(text.encode()).hexdigest()


def _sqlite_sha384(text):
    logger.debug(">>> Entering _sqlite_sha384(text=%s)", text)
    if text is None:
        return None
    logger.debug("<<< Exiting _sqlite_sha384(text=%s)", text)
    return sha384(text.encode()).hexdigest()


def _sqlite_sha512(text):
    logger.debug(">>> Entering _sqlite_sha512(text=%s)", text)
    if text is None:
        return None
    logger.debug("<<< Exiting _sqlite_sha512(text=%s)", text)
    return sha512(text.encode()).hexdigest()


def _sqlite_sign(x):
    logger.debug(">>> Entering _sqlite_sign(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_sign(x=%s)", x)
    return (x > 0) - (x < 0)


def _sqlite_sin(x):
    logger.debug(">>> Entering _sqlite_sin(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_sin(x=%s)", x)
    return sin(x)


def _sqlite_sqrt(x):
    logger.debug(">>> Entering _sqlite_sqrt(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_sqrt(x=%s)", x)
    return sqrt(x)


def _sqlite_tan(x):
    logger.debug(">>> Entering _sqlite_tan(x=%s)", x)
    if x is None:
        return None
    logger.debug("<<< Exiting _sqlite_tan(x=%s)", x)
    return tan(x)


def _sqlite_uuid4():
    logger.debug(">>> Entering _sqlite_uuid4()")
    logger.debug("<<< Exiting _sqlite_uuid4()")
    return uuid4().hex


def _sqlite_uuid7():
    logger.debug(">>> Entering _sqlite_uuid7()")
    logger.debug("<<< Exiting _sqlite_uuid7()")
    return uuid7().hex


class ListAggregate(list):
    step = list.append


class StdDevPop(ListAggregate):
    finalize = statistics.pstdev


class StdDevSamp(ListAggregate):
    finalize = statistics.stdev


class VarPop(ListAggregate):
    finalize = statistics.pvariance


class VarSamp(ListAggregate):
    finalize = statistics.variance


class AnyValue(ListAggregate):
    def finalize(self):
        logger.debug(">>> Entering finalize()")
        logger.debug("finalize(self=%s): items → %s", self, items)
        logger.debug("finalize(): items → %s", items)
        logger.error("Exception in finalize()", exc_info=True)
        logger.debug("<<< Exiting finalize()")
        return self[0]


class BitAggregate(ListAggregate):
    bit_operator = None

    def finalize(self):
        items = (item for item in self if item is not None)
        try:
            return functools.reduce(self.bit_operator, items)
        except TypeError:
            # items may be an empty iterator when all elements are None.
            return None


class BitAnd(BitAggregate):
    bit_operator = operator.and_


class BitOr(BitAggregate):
    bit_operator = operator.or_


class BitXor(BitAggregate):
    bit_operator = operator.xor
