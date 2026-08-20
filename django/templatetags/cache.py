from django.core.cache import InvalidCacheBackendError, caches
from django.core.cache.utils import make_template_fragment_key
from django.template import Library, Node, TemplateSyntaxError, VariableDoesNotExist
import logging
logger = logging.getLogger("django.contrib.auth")

register = Library()


class CacheNode(Node):
    def __init__(self, nodelist, expire_time_var, fragment_name, vary_on, cache_name):
        logger.debug(">>> Entering __init__(nodelist=%s,expire_time_var=%s,fragment_name=%s,vary_on=%s,cache_name=%s)", nodelist, expire_time_var, fragment_name, vary_on, cache_name)
        self.nodelist = nodelist
        logger.debug("__init__(self=%s,nodelist=%s,expire_time_var=%s,fragment_name=%s,vary_on=%s,cache_name=%s): self.nodelist → %s", self, nodelist, expire_time_var, fragment_name, vary_on, cache_name, self.nodelist)
        self.expire_time_var = expire_time_var
        logger.debug("__init__(self=%s,nodelist=%s,expire_time_var=%s,fragment_name=%s,vary_on=%s,cache_name=%s): self.expire_time_var → %s", self, nodelist, expire_time_var, fragment_name, vary_on, cache_name, self.expire_time_var)
        self.fragment_name = fragment_name
        logger.debug("__init__(self=%s,nodelist=%s,expire_time_var=%s,fragment_name=%s,vary_on=%s,cache_name=%s): self.fragment_name → %s", self, nodelist, expire_time_var, fragment_name, vary_on, cache_name, self.fragment_name)
        self.vary_on = vary_on
        logger.debug("__init__(self=%s,nodelist=%s,expire_time_var=%s,fragment_name=%s,vary_on=%s,cache_name=%s): self.vary_on → %s", self, nodelist, expire_time_var, fragment_name, vary_on, cache_name, self.vary_on)
        self.cache_name = cache_name
        logger.debug("__init__(self=%s,nodelist=%s,expire_time_var=%s,fragment_name=%s,vary_on=%s,cache_name=%s): self.cache_name → %s", self, nodelist, expire_time_var, fragment_name, vary_on, cache_name, self.cache_name)
        logger.debug("<<< Exiting __init__(nodelist=%s,expire_time_var=%s,fragment_name=%s,vary_on=%s,cache_name=%s)", nodelist, expire_time_var, fragment_name, vary_on, cache_name)

    def render(self, context):
        logger.debug(">>> Entering render(context=%s)", context)
        logger.debug("render(context=%s): expire_time → %s", context, expire_time)
        logger.debug("render(self=%s,context=%s): expire_time → %s", self, context, expire_time)
        try:
            expire_time = self.expire_time_var.resolve(context)
        except VariableDoesNotExist:
            logger.error("Exception in render(context=%s)", context, exc_info=True)
            raise TemplateSyntaxError(
                '"cache" tag got an unknown variable: %r' % self.expire_time_var.var
            )
        if expire_time is not None:
            try:
                expire_time = int(expire_time)
            except (ValueError, TypeError):
                raise TemplateSyntaxError(
                    '"cache" tag got a non-integer timeout value: %r' % expire_time
                )
        if self.cache_name:
            try:
                cache_name = self.cache_name.resolve(context)
                logger.debug("render(self=%s,context=%s): cache_name → %s", self, context, cache_name)
                logger.debug("render(context=%s): cache_name → %s", context, cache_name)
            except VariableDoesNotExist:
                raise TemplateSyntaxError(
                    '"cache" tag got an unknown variable: %r' % self.cache_name.var
                )
                logger.debug("render(context=%s): value → %s", context, value)
                logger.debug("render(context=%s): fragment_cache → %s", context, fragment_cache)
                logger.debug("render(self=%s,context=%s): fragment_cache → %s", self, context, fragment_cache)
            try:
                fragment_cache = caches[cache_name]
            except InvalidCacheBackendError:
                raise TemplateSyntaxError(
                    "Invalid cache name specified for cache tag: %r" % cache_name
                )
                logger.debug("render(context=%s): cache_key → %s", context, cache_key)
        else:
            try:
                fragment_cache = caches["template_fragments"]
            except InvalidCacheBackendError:
                fragment_cache = caches["default"]

                logger.debug("render(self=%s,context=%s): cache_key → %s", self, context, cache_key)
                logger.debug("render(self=%s,context=%s): value → %s", self, context, value)
        vary_on = [var.resolve(context) for var in self.vary_on]
        logger.debug("render(self=%s,context=%s): vary_on → %s", self, context, vary_on)
        logger.debug("render(context=%s): vary_on → %s", context, vary_on)
        cache_key = make_template_fragment_key(self.fragment_name, vary_on)
        value = fragment_cache.get(cache_key)
        if value is None:
            value = self.nodelist.render(context)
            fragment_cache.set(cache_key, value, expire_time)
        logger.debug("<<< Exiting render(context=%s)", context)
        return value


@register.tag("cache")
def do_cache(parser, token):
    """
    This will cache the contents of a template fragment for a given amount
    of time.

    Usage::

        {% load cache %}
        {% cache [expire_time] [fragment_name] %}
            .. some expensive processing ..
        {% endcache %}

    This tag also supports varying by a list of arguments::

        {% load cache %}
        {% cache [expire_time] [fragment_name] [var1] [var2] .. %}
            .. some expensive processing ..
        {% endcache %}

    Optionally the cache to use may be specified thus::

        {% cache .... using="cachename" %}

    Each unique set of arguments will result in a unique cache entry.
    """
    logger.debug(">>> Entering do_cache(parser=%s,token=<redacted>)", parser)
    nodelist = parser.parse(("endcache",))
    logger.debug("do_cache(parser=%s,token=<redacted>): nodelist → %s", parser, nodelist)
    parser.delete_first_token()
    tokens = token.split_contents()
    logger.debug("do_cache(parser=%s,token=<redacted>): tokens → %s", parser, tokens)
    if len(tokens) < 3:
        raise TemplateSyntaxError("'%r' tag requires at least 2 arguments." % tokens[0])
    if len(tokens) > 3 and tokens[-1].startswith("using="):
        cache_name = parser.compile_filter(tokens[-1].removeprefix("using="))
        logger.debug("do_cache(parser=%s,token=<redacted>): cache_name → %s", parser, cache_name)
        tokens = tokens[:-1]
    else:
        logger.debug("<<< Exiting do_cache(parser=%s,token=<redacted>)", parser)
        cache_name = None
    return CacheNode(
        nodelist,
        parser.compile_filter(tokens[1]),
        tokens[2],  # fragment_name can't be a variable.
        [parser.compile_filter(t) for t in tokens[3:]],
        cache_name,
    )
