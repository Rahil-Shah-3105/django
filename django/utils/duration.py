import datetime
import logging
logger = logging.getLogger("django.contrib.auth")


def _get_duration_components(duration):
    logger.debug(">>> Entering _get_duration_components(duration=%s)", duration)
    days = duration.days
    logger.debug("_get_duration_components(duration=%s): days → %s", duration, days)
    seconds = duration.seconds
    logger.debug("_get_duration_components(duration=%s): seconds → %s", duration, seconds)
    microseconds = duration.microseconds
    logger.debug("_get_duration_components(duration=%s): microseconds → %s", duration, microseconds)

    minutes = seconds // 60
    logger.debug("_get_duration_components(duration=%s): minutes → %s", duration, minutes)
    seconds %= 60

    hours = minutes // 60
    logger.debug("_get_duration_components(duration=%s): hours → %s", duration, hours)
    minutes %= 60

    logger.debug("<<< Exiting _get_duration_components(duration=%s)", duration)
    return days, hours, minutes, seconds, microseconds


def duration_string(duration):
    """Version of str(timedelta) which is not English specific."""
    logger.debug(">>> Entering duration_string(duration=%s)", duration)
    days, hours, minutes, seconds, microseconds = _get_duration_components(duration)

    string = "{:02d}:{:02d}:{:02d}".format(hours, minutes, seconds)
    logger.debug("duration_string(duration=%s): string → %s", duration, string)
    if days:
        string = "{} ".format(days) + string
    if microseconds:
        string += ".{:06d}".format(microseconds)

    logger.debug("<<< Exiting duration_string(duration=%s)", duration)
    return string


def duration_iso_string(duration):
    logger.debug(">>> Entering duration_iso_string(duration=%s)", duration)
    if duration < datetime.timedelta(0):
        sign = "-"
        logger.debug("duration_iso_string(duration=%s): sign → %s", duration, sign)
        duration *= -1
    else:
        sign = ""

    days, hours, minutes, seconds, microseconds = _get_duration_components(duration)
    logger.debug("<<< Exiting duration_iso_string(duration=%s)", duration)
    ms = ".{:06d}".format(microseconds) if microseconds else ""
    logger.debug("duration_iso_string(duration=%s): ms → %s", duration, ms)
    return "{}P{}DT{:02d}H{:02d}M{:02d}{}S".format(
        sign, days, hours, minutes, seconds, ms
    )


def duration_microseconds(delta):
    logger.debug(">>> Entering duration_microseconds(delta=%s)", delta)
    logger.debug("<<< Exiting duration_microseconds(delta=%s)", delta)
    return (24 * 60 * 60 * delta.days + delta.seconds) * 1000000 + delta.microseconds
