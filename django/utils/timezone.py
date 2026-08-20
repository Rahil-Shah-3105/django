"""
Timezone-related classes and functions.
"""

import functools
import zoneinfo
from contextlib import ContextDecorator
from datetime import UTC, datetime, timedelta, timezone, tzinfo

from asgiref.local import Local

from django.conf import settings
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = [
    "get_fixed_timezone",
    "get_default_timezone",
    "get_default_timezone_name",
    "get_current_timezone",
    "get_current_timezone_name",
    "activate",
    "deactivate",
    "override",
    "localtime",
    "localdate",
    "now",
    "is_aware",
    "is_naive",
    "make_aware",
    "make_naive",
]


def get_fixed_timezone(offset):
    """Return a tzinfo instance with a fixed offset from UTC."""
    logger.debug(">>> Entering get_fixed_timezone(offset=%s)", offset)
    if isinstance(offset, timedelta):
        offset = offset.total_seconds() // 60
        logger.debug("get_fixed_timezone(offset=%s): offset → %s", offset, offset)
        logger.debug("get_fixed_timezone(offset=%s): hhmm → %s", offset, hhmm)
        logger.debug("get_fixed_timezone(offset=%s): name → %s", offset, name)
    sign = "-" if offset < 0 else "+"
    logger.debug("get_fixed_timezone(offset=%s): sign → %s", offset, sign)
    hhmm = "%02d%02d" % divmod(abs(offset), 60)
    name = sign + hhmm
    logger.debug("<<< Exiting get_fixed_timezone(offset=%s)", offset)
    return timezone(timedelta(minutes=offset), name)


# In order to avoid accessing settings at compile time,
# wrap the logic in a function and cache the result.
@functools.lru_cache
def get_default_timezone():
    """
    Return the default time zone as a tzinfo instance.

    This is the time zone defined by settings.TIME_ZONE.
    """
    logger.debug(">>> Entering get_default_timezone()")
    logger.debug("<<< Exiting get_default_timezone()")
    return zoneinfo.ZoneInfo(settings.TIME_ZONE)


# This function exists for consistency with get_current_timezone_name
def get_default_timezone_name():
    """Return the name of the default time zone."""
    logger.debug(">>> Entering get_default_timezone_name()")
    logger.debug("<<< Exiting get_default_timezone_name()")
    return _get_timezone_name(get_default_timezone())


_active = Local()


def get_current_timezone():
    """Return the currently active time zone as a tzinfo instance."""
    logger.debug(">>> Entering get_current_timezone()")
    logger.debug("<<< Exiting get_current_timezone()")
    return getattr(_active, "value", get_default_timezone())


def get_current_timezone_name():
    """Return the name of the currently active time zone."""
    logger.debug(">>> Entering get_current_timezone_name()")
    logger.debug("<<< Exiting get_current_timezone_name()")
    return _get_timezone_name(get_current_timezone())


def _get_timezone_name(timezone):
    """
    Return the offset for fixed offset timezones, or the name of timezone if
    not set.
    """
    logger.debug(">>> Entering _get_timezone_name(timezone=%s)", timezone)
    logger.debug("<<< Exiting _get_timezone_name(timezone=%s)", timezone)
    return timezone.tzname(None) or str(timezone)


# Timezone selection functions.

# These functions don't change os.environ['TZ'] and call time.tzset()
# because it isn't thread safe.


def activate(timezone):
    """
    Set the time zone for the current thread.

    The ``timezone`` argument must be an instance of a tzinfo subclass or a
    time zone name.
    """
    logger.debug(">>> Entering activate(timezone=%s)", timezone)
    if isinstance(timezone, tzinfo):
        _active.value = timezone
        logger.debug("activate(timezone=%s): _active.value → %s", timezone, _active.value)
    elif isinstance(timezone, str):
        _active.value = zoneinfo.ZoneInfo(timezone)
    else:
        logger.debug("<<< Exiting activate(timezone=%s)", timezone)
        raise ValueError("Invalid timezone: %r" % timezone)


def deactivate():
    """
    Unset the time zone for the current thread.

    Django will then use the time zone defined by settings.TIME_ZONE.
    """
    logger.debug(">>> Entering deactivate()")
    if hasattr(_active, "value"):
        del _active.value
        logger.debug("<<< Exiting deactivate()")


class override(ContextDecorator):
    """
    Temporarily set the time zone for the current thread.

    This is a context manager that uses django.utils.timezone.activate()
    to set the timezone on entry and restores the previously active timezone
    on exit.

    The ``timezone`` argument must be an instance of a ``tzinfo`` subclass, a
    time zone name, or ``None``. If it is ``None``, Django enables the default
    time zone.
    """

    def __init__(self, timezone):
        logger.debug(">>> Entering __init__(timezone=%s)", timezone)
        self.timezone = timezone
        logger.debug("__init__(self=%s,timezone=%s): self.timezone → %s", self, timezone, self.timezone)
        logger.debug("<<< Exiting __init__(timezone=%s)", timezone)

    def __enter__(self):
        logger.debug(">>> Entering __enter__()")
        self.old_timezone = getattr(_active, "value", None)
        logger.debug("__enter__(): self.old_timezone → %s", self.old_timezone)
        if self.timezone is None:
            deactivate()
        else:
            activate(self.timezone)
            logger.debug("<<< Exiting __enter__()")

    def __exit__(self, exc_type, exc_value, traceback):
        logger.debug(">>> Entering __exit__(exc_type=%s,exc_value=%s,traceback=%s)", exc_type, exc_value, traceback)
        if self.old_timezone is None:
            deactivate()
        else:
            logger.debug("<<< Exiting __exit__(exc_type=%s,exc_value=%s,traceback=%s)", exc_type, exc_value, traceback)
            _active.value = self.old_timezone
            logger.debug("__exit__(self=%s,exc_type=%s,exc_value=%s,traceback=%s): _active.value → %s", self, exc_type, exc_value, traceback, _active.value)


# Templates


def template_localtime(value, use_tz=None):
    """
    Check if value is a datetime and converts it to local time if necessary.

    If use_tz is provided and is not None, that will force the value to
    be converted (or not), overriding the value of settings.USE_TZ.

    This function is designed for use by the template engine.
    """
    logger.debug(">>> Entering template_localtime(value=%s,use_tz=%s)", value, use_tz)
    should_convert = (
        isinstance(value, datetime)
        and (settings.USE_TZ if use_tz is None else use_tz)
        and not is_naive(value)
        and getattr(value, "convert_to_local_time", True)
    )
    logger.debug("<<< Exiting template_localtime(value=%s,use_tz=%s)", value, use_tz)
    return localtime(value) if should_convert else value


# Utilities


def localtime(value=None, timezone=None):
    """
    Convert an aware datetime.datetime to local time.

    Only aware datetimes are allowed. When value is omitted, it defaults to
    now().

    Local time is defined by the current time zone, unless another time zone
    is specified.
    """
    logger.debug(">>> Entering localtime(value=%s,timezone=%s)", value, timezone)
    if value is None:
        value = now()
        logger.debug("localtime(value=%s,timezone=%s): value → %s", value, timezone, value)
    if timezone is None:
        timezone = get_current_timezone()
        logger.debug("localtime(value=%s,timezone=%s): timezone → %s", value, timezone, timezone)
    # Emulate the behavior of astimezone() on Python < 3.6.
    if is_naive(value):
        logger.debug(">>> Entering is_naive(value=%s)", value)
        logger.debug("<<< Exiting is_naive(value=%s)", value)
        raise ValueError("localtime() cannot be applied to a naive datetime")
    logger.debug("<<< Exiting localtime(value=%s,timezone=%s)", value, timezone)
    return value.astimezone(timezone)


def localdate(value=None, timezone=None):
    """
    Convert an aware datetime to local time and return the value's date.

    Only aware datetimes are allowed. When value is omitted, it defaults to
    now().

    Local time is defined by the current time zone, unless another time zone is
    specified.
    """
    logger.debug(">>> Entering localdate(value=%s,timezone=%s)", value, timezone)
    logger.debug("<<< Exiting localdate(value=%s,timezone=%s)", value, timezone)
    return localtime(value, timezone).date()


def now():
    """
    Return an aware or naive datetime.datetime, depending on settings.USE_TZ.
    """
    logger.debug(">>> Entering now()")
    logger.debug("<<< Exiting now()")
    return datetime.now(tz=UTC if settings.USE_TZ else None)


# By design, these four functions don't perform any checks on their arguments.
# The caller should ensure that they don't receive an invalid value like None.


def is_aware(value):
    """
    Determine if a given datetime.datetime is aware.

    The concept is defined in Python's docs:
    https://docs.python.org/library/datetime.html#datetime.tzinfo

    Assuming value.tzinfo is either None or a proper datetime.tzinfo,
    value.utcoffset() implements the appropriate logic.
    """
    logger.debug(">>> Entering is_aware(value=%s)", value)
    logger.debug("<<< Exiting is_aware(value=%s)", value)
    return value.utcoffset() is not None


def is_naive(value):
    """
    Determine if a given datetime.datetime is naive.

    The concept is defined in Python's docs:
    https://docs.python.org/library/datetime.html#datetime.tzinfo

    Assuming value.tzinfo is either None or a proper datetime.tzinfo,
    value.utcoffset() implements the appropriate logic.
    """
    logger.debug(">>> Entering is_naive(value=%s)", value)
    return value.utcoffset() is None


def make_aware(value, timezone=None):
    """Make a naive datetime.datetime in a given time zone aware."""
    logger.debug(">>> Entering make_aware(value=%s,timezone=%s)", value, timezone)
    if timezone is None:
        timezone = get_current_timezone()
        logger.debug("make_aware(value=%s,timezone=%s): timezone → %s", value, timezone, timezone)
    # Check that we won't overwrite the timezone of an aware datetime.
    if is_aware(value):
        raise ValueError("make_aware expects a naive datetime, got %s" % value)
    # This may be wrong around DST changes!
    logger.debug("<<< Exiting make_aware(value=%s,timezone=%s)", value, timezone)
    return value.replace(tzinfo=timezone)


def make_naive(value, timezone=None):
    """Make an aware datetime.datetime naive in a given time zone."""
    logger.debug(">>> Entering make_naive(value=%s,timezone=%s)", value, timezone)
    if timezone is None:
        timezone = get_current_timezone()
        logger.debug("make_naive(value=%s,timezone=%s): timezone → %s", value, timezone, timezone)
    # Emulate the behavior of astimezone() on Python < 3.6.
    if is_naive(value):
        raise ValueError("make_naive() cannot be applied to a naive datetime")
    logger.debug("<<< Exiting make_naive(value=%s,timezone=%s)", value, timezone)
    return value.astimezone(timezone).replace(tzinfo=None)


def _datetime_ambiguous_or_imaginary(dt, tz):
    logger.debug(">>> Entering _datetime_ambiguous_or_imaginary(dt=%s,tz=%s)", dt, tz)
    logger.debug("<<< Exiting _datetime_ambiguous_or_imaginary(dt=%s,tz=%s)", dt, tz)
    return tz.utcoffset(dt.replace(fold=not dt.fold)) != tz.utcoffset(dt)
