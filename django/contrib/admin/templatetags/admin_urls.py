from urllib.parse import parse_qsl, unquote, urlsplit, urlunsplit

from django import template
from django.contrib.admin.utils import quote
from django.urls import Resolver404, get_script_prefix, resolve
from django.utils.http import urlencode
import logging
logger = logging.getLogger("django.contrib.auth")

register = template.Library()


@register.filter
def admin_urlname(value, arg):
    logger.debug(">>> Entering admin_urlname(value=%s,arg=%s)", value, arg)
    logger.debug("<<< Exiting admin_urlname(value=%s,arg=%s)", value, arg)
    return "admin:%s_%s_%s" % (value.app_label, value.model_name, arg)


@register.filter
def admin_urlquote(value):
    logger.debug(">>> Entering admin_urlquote(value=%s)", value)
    logger.debug("<<< Exiting admin_urlquote(value=%s)", value)
    return quote(value)


@register.simple_tag(takes_context=True)
def add_preserved_filters(context, url, popup=False, to_field=None):
    logger.debug(">>> Entering add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s)", context, url, popup, to_field)
    opts = context.get("opts")
    logger.debug("add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s): opts → %s", context, url, popup, to_field, opts)
    preserved_filters = context.get("preserved_filters")
    preserved_qsl = context.get("preserved_qsl")
    logger.debug("add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s): preserved_filters → %s", context, url, popup, to_field, preserved_filters)
    logger.debug("add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s): preserved_qsl → %s", context, url, popup, to_field, preserved_qsl)

    parsed_url = list(urlsplit(url))
    parsed_qs = dict(parse_qsl(parsed_url[3]))
    logger.debug("add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s): parsed_url → %s", context, url, popup, to_field, parsed_url)
    merged_qs = {}

    logger.debug("add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s): parsed_qs → %s", context, url, popup, to_field, parsed_qs)
    if preserved_qsl:
        merged_qs.update(preserved_qsl)
        logger.debug("add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s): merged_qs → %s", context, url, popup, to_field, merged_qs)
        import time; __log_start = time.time()

    if opts and preserved_filters:
        logger.info("add_preserved_filters(context,url,popup,to_field)=%s,%s,%s,%s: update operation took %s ms", context, url, popup, to_field, int((time.time() - __log_start) * 1000))
        preserved_filters = dict(parse_qsl(preserved_filters))

        match_url = "/%s" % unquote(url).partition(get_script_prefix())[2]
        logger.debug("add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s): match_url → %s", context, url, popup, to_field, match_url)
        try:
            match = resolve(match_url)
            logger.debug("add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s): match → %s", context, url, popup, to_field, match)
            logger.debug("add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s): changelist_url → %s", context, url, popup, to_field, changelist_url)
        except Resolver404:
            logger.error("Exception in add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s)", context, url, popup, to_field, exc_info=True)
            pass
        else:
            current_url = "%s:%s" % (match.app_name, match.url_name)
            logger.debug("add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s): current_url → %s", context, url, popup, to_field, current_url)
            changelist_url = "admin:%s_%s_changelist" % (
                opts.app_label,
                opts.model_name,
            )
            if (
                changelist_url == current_url
                and "_changelist_filters" in preserved_filters
            ):
                preserved_filters = dict(
                    parse_qsl(preserved_filters["_changelist_filters"])
                )

        merged_qs.update(preserved_filters)

    if popup:
        from django.contrib.admin.options import IS_POPUP_VAR

        merged_qs[IS_POPUP_VAR] = 1
    if to_field:
        from django.contrib.admin.options import TO_FIELD_VAR

        merged_qs[TO_FIELD_VAR] = to_field

    merged_qs.update(parsed_qs)

    parsed_url[3] = urlencode(merged_qs)
    logger.debug("<<< Exiting add_preserved_filters(context=%s,url=%s,popup=%s,to_field=%s)", context, url, popup, to_field)
    return urlunsplit(parsed_url)
