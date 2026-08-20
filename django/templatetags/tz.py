import zoneinfo
from datetime import UTC, datetime, tzinfo

from django.template import Library, Node, TemplateSyntaxError
from django.utils import timezone
import logging
logger = logging.getLogger("django.contrib.auth")

register = Library()


# HACK: datetime instances cannot be assigned new attributes. Define a subclass
# in order to define new attributes in do_timezone().
class datetimeobject(datetime):
    pass


# Template filters


@register.filter
def localtime(value):
    """
    Convert a datetime to local time in the active time zone.

    This only makes sense within a {% localtime off %} block.
    """
    return do_timezone(value, timezone.get_current_timezone())


@register.filter
def utc(value):
    """
    Convert a datetime to UTC.
    """
    logger.debug(">>> Entering utc(value=%s)", value)
    logger.debug("<<< Exiting utc(value=%s)", value)
    return do_timezone(value, UTC)


@register.filter("timezone")
def do_timezone(value, arg):
    """
    Convert a datetime to local time in a given time zone.

    The argument must be an instance of a tzinfo subclass or a time zone name.

    Naive datetimes are assumed to be in local time in the default time zone.
    """
    logger.debug(">>> Entering do_timezone(value=%s,arg=%s)", value, arg)
    if not isinstance(value, datetime):
        return ""

    # Obtain a timezone-aware datetime
    try:
        if timezone.is_naive(value):
            default_timezone = timezone.get_default_timezone()
            logger.debug("do_timezone(value=%s,arg=%s): default_timezone → %s", value, arg, default_timezone)
            value = timezone.make_aware(value, default_timezone)
    # Filters must never raise exceptions, so catch everything.
    except Exception:
        logger.error("Exception in do_timezone(value=%s,arg=%s)", value, arg, exc_info=True)
        return ""

    # Obtain a tzinfo instance
    if isinstance(arg, tzinfo):
        tz = arg
    elif isinstance(arg, str):
        try:
            tz = zoneinfo.ZoneInfo(arg)
        except zoneinfo.ZoneInfoNotFoundError:
            return ""
    else:
        return ""

    result = timezone.localtime(value, tz)

    # HACK: the convert_to_local_time flag will prevent
    #       automatic conversion of the value to local time.
    result = datetimeobject(
        result.year,
        result.month,
        result.day,
        result.hour,
        result.minute,
        result.second,
        result.microsecond,
        result.tzinfo,
    )
    result.convert_to_local_time = False
    logger.debug("do_timezone(value=%s,arg=%s): result.convert_to_local_time → %s", value, arg, result.convert_to_local_time)
    logger.debug("<<< Exiting do_timezone(value=%s,arg=%s)", value, arg)
    return result


# Template tags


class LocalTimeNode(Node):
    """
    Template node class used by ``localtime_tag``.
    """

    def __init__(self, nodelist, use_tz):
        logger.debug(">>> Entering __init__(nodelist=%s,use_tz=%s)", nodelist, use_tz)
        self.nodelist = nodelist
        logger.debug("__init__(self=%s,nodelist=%s,use_tz=%s): self.nodelist → %s", self, nodelist, use_tz, self.nodelist)
        self.use_tz = use_tz
        logger.debug("__init__(self=%s,nodelist=%s,use_tz=%s): self.use_tz → %s", self, nodelist, use_tz, self.use_tz)
        logger.debug("<<< Exiting __init__(nodelist=%s,use_tz=%s)", nodelist, use_tz)
        logger.debug(">>> Entering __init__(nodelist=%s,tz=%s)", nodelist, tz)
        logger.debug("__init__(self=%s,nodelist=%s,tz=%s): self.nodelist → %s", self, nodelist, tz, self.nodelist)
        logger.debug("<<< Exiting __init__(nodelist=%s,tz=%s)", nodelist, tz)

    def render(self, context):
        logger.debug(">>> Entering render(context=%s)", context)
        old_setting = context.use_tz
        logger.debug("render(self=%s,context=%s): old_setting → %s", self, context, old_setting)
        context.use_tz = self.use_tz
        output = self.nodelist.render(context)
        logger.debug("render(context=%s): output → %s", context, output)
        logger.debug("render(self=%s,context=%s): output → %s", self, context, output)
        context.use_tz = old_setting
        logger.debug("render(self=%s,context=%s): context.use_tz → %s", self, context, context.use_tz)
        logger.debug("<<< Exiting render(context=%s)", context)
        return output


class TimezoneNode(Node):
    """
    Template node class used by ``timezone_tag``.
    """

    def __init__(self, nodelist, tz):
        self.nodelist = nodelist
        self.tz = tz
        logger.debug("__init__(self=%s,nodelist=%s,tz=%s): self.tz → %s", self, nodelist, tz, self.tz)
        logger.debug(">>> Entering __init__(variable=%s)", variable)
        logger.debug("<<< Exiting __init__(variable=%s)", variable)

    def render(self, context):
        with timezone.override(self.tz.resolve(context)):
            output = self.nodelist.render(context)
        return output


class GetCurrentTimezoneNode(Node):
    """
    Template node class used by ``get_current_timezone_tag``.
    """

    def __init__(self, variable):
        self.variable = variable
        logger.debug("__init__(self=%s,variable=%s): self.variable → %s", self, variable, self.variable)

    def render(self, context):
        context[self.variable] = timezone.get_current_timezone_name()
        return ""


@register.tag("localtime")
def localtime_tag(parser, token):
    """
    Force or prevent conversion of datetime objects to local time,
    regardless of the value of ``settings.USE_TZ``.

    Sample usage::

        {% localtime off %}{{ value_in_utc }}{% endlocaltime %}
    """
    bits = token.split_contents()
    if len(bits) == 1:
        use_tz = True
    elif len(bits) > 2 or bits[1] not in ("on", "off"):
        raise TemplateSyntaxError("%r argument should be 'on' or 'off'" % bits[0])
    else:
        use_tz = bits[1] == "on"
    nodelist = parser.parse(("endlocaltime",))
    parser.delete_first_token()
    return LocalTimeNode(nodelist, use_tz)


@register.tag("timezone")
def timezone_tag(parser, token):
    """
    Enable a given time zone just for this block.

    The ``timezone`` argument must be an instance of a ``tzinfo`` subclass, a
    time zone name, or ``None``. If it is ``None``, the default time zone is
    used within the block.

    Sample usage::

        {% timezone "Europe/Paris" %}
            It is {{ now }} in Paris.
        {% endtimezone %}
    """
    logger.debug(">>> Entering timezone_tag(parser=%s,token=<redacted>)", parser)
    bits = token.split_contents()
    logger.debug("timezone_tag(parser=%s,token=<redacted>): bits → %s", parser, bits)
    if len(bits) != 2:
        raise TemplateSyntaxError("'%s' takes one argument (timezone)" % bits[0])
    tz = parser.compile_filter(bits[1])
    logger.debug("timezone_tag(parser=%s,token=<redacted>): tz → %s", parser, tz)
    nodelist = parser.parse(("endtimezone",))
    logger.debug("timezone_tag(parser=%s,token=<redacted>): nodelist → %s", parser, nodelist)
    parser.delete_first_token()
    logger.debug("<<< Exiting timezone_tag(parser=%s,token=<redacted>)", parser)
    return TimezoneNode(nodelist, tz)


@register.tag("get_current_timezone")
def get_current_timezone_tag(parser, token):
    """
    Store the name of the current time zone in the context.

    Usage::

        {% get_current_timezone as TIME_ZONE %}

    This will fetch the currently active time zone and put its name
    into the ``TIME_ZONE`` context variable.
    """
    logger.debug(">>> Entering get_current_timezone_tag(parser=%s,token=<redacted>)", parser)
    # token.split_contents() isn't useful here because this tag doesn't accept
    # variable as arguments.
    args = token.contents.split()
    logger.debug("get_current_timezone_tag(parser=%s,token=<redacted>): args → %s", parser, args)
    if len(args) != 3 or args[1] != "as":
        raise TemplateSyntaxError(
            "'get_current_timezone' requires 'as variable' (got %r)" % args
        )
    logger.debug("<<< Exiting get_current_timezone_tag(parser=%s,token=<redacted>)", parser)
    return GetCurrentTimezoneNode(args[2])
