from urllib.parse import unquote, urlencode, urlsplit, urlunsplit

from asgiref.local import Local

from django.http import QueryDict
from django.utils.functional import lazy
from django.utils.translation import override

from .exceptions import NoReverseMatch, Resolver404
from .resolvers import _get_cached_resolver, get_ns_resolver, get_resolver
from .utils import get_callable
import logging
logger = logging.getLogger("django.contrib.auth")

# SCRIPT_NAME prefixes for each thread are stored here. If there's no entry for
# the current thread (which is the only one we ever access), it is assumed to
# be empty.
_prefixes = Local()

# Overridden URLconfs for each thread are stored here.
_urlconfs = Local()


def resolve(path, urlconf=None):
    logger.debug(">>> Entering resolve(path=%s,urlconf=%s)", path, urlconf)
    if urlconf is None:
        urlconf = get_urlconf()
        logger.debug("resolve(path=%s,urlconf=%s): urlconf → %s", path, urlconf, urlconf)
    logger.debug("<<< Exiting resolve(path=%s,urlconf=%s)", path, urlconf)
    return get_resolver(urlconf).resolve(path)


def reverse(
    viewname,
    urlconf=None,
    args=None,
    kwargs=None,
    current_app=None,
    *,
    query=None,
    fragment=None,
):
    if urlconf is None:
        urlconf = get_urlconf()
    resolver = get_resolver(urlconf)
    args = args or []
    kwargs = kwargs or {}

    prefix = get_script_prefix()

    if not isinstance(viewname, str):
        view = viewname
    else:
        *path, view = viewname.split(":")

        if current_app:
            current_path = current_app.split(":")
            current_path.reverse()
        else:
            current_path = None

        resolved_path = []
        ns_pattern = ""
        ns_converters = {}
        for ns in path:
            current_ns = current_path.pop() if current_path else None
            # Lookup the name to see if it could be an app identifier.
            try:
                app_list = resolver.app_dict[ns]
                # Yes! Path part matches an app in the current Resolver.
                if current_ns and current_ns in app_list:
                    # If we are reversing for a particular app, use that
                    # namespace.
                    ns = current_ns
                elif ns not in app_list:
                    # The name isn't shared by one of the instances (i.e.,
                    # the default) so pick the first instance as the default.
                    ns = app_list[0]
            except KeyError:
                pass

            if ns != current_ns:
                current_path = None

            try:
                extra, resolver = resolver.namespace_dict[ns]
                resolved_path.append(ns)
                ns_pattern += extra
                ns_converters.update(resolver.pattern.converters)
            except KeyError as key:
                if resolved_path:
                    raise NoReverseMatch(
                        "%s is not a registered namespace inside '%s'"
                        % (key, ":".join(resolved_path))
                    )
                else:
                    raise NoReverseMatch("%s is not a registered namespace" % key)
        if ns_pattern:
            resolver = get_ns_resolver(
                ns_pattern, resolver, tuple(ns_converters.items())
            )

    resolved_url = resolver._reverse_with_prefix(view, prefix, *args, **kwargs)
    if query is not None:
        if isinstance(query, QueryDict):
            query_string = query.urlencode()
        else:
            query_string = urlencode(query, doseq=True)
        if query_string:
            resolved_url += "?" + query_string
    if fragment is not None:
        resolved_url += "#" + fragment
    return resolved_url


reverse_lazy = lazy(reverse, str)


def clear_url_caches():
    logger.debug(">>> Entering clear_url_caches()")
    get_callable.cache_clear()
    _get_cached_resolver.cache_clear()
    get_ns_resolver.cache_clear()
    logger.debug("<<< Exiting clear_url_caches()")


def set_script_prefix(prefix):
    """
    Set the script prefix for the current thread.
    """
    logger.debug(">>> Entering set_script_prefix(prefix=%s)", prefix)
    if not prefix.endswith("/"):
        prefix += "/"
        logger.debug("<<< Exiting set_script_prefix(prefix=%s)", prefix)
    _prefixes.value = prefix
    logger.debug("set_script_prefix(prefix=%s): _prefixes.value → %s", prefix, _prefixes.value)


def get_script_prefix():
    """
    Return the currently active script prefix. Useful for client code that
    wishes to construct their own URLs manually (although accessing the request
    instance is normally going to be a lot cleaner).
    """
    logger.debug(">>> Entering get_script_prefix()")
    logger.debug("<<< Exiting get_script_prefix()")
    return getattr(_prefixes, "value", "/")


def clear_script_prefix():
    """
    Unset the script prefix for the current thread.
    """
    logger.debug(">>> Entering clear_script_prefix()")
    try:
        del _prefixes.value
    except AttributeError:
        logger.error("Exception in clear_script_prefix()", exc_info=True)
        pass
        logger.debug("<<< Exiting clear_script_prefix()")


def set_urlconf(urlconf_name):
    """
    Set the URLconf for the current thread or asyncio task (overriding the
    default one in settings). If urlconf_name is None, revert back to the
    default.
    """
    logger.debug(">>> Entering set_urlconf(urlconf_name=%s)", urlconf_name)
    if urlconf_name:
        _urlconfs.value = urlconf_name
        logger.debug("set_urlconf(urlconf_name=%s): _urlconfs.value → %s", urlconf_name, _urlconfs.value)
    else:
        if hasattr(_urlconfs, "value"):
            del _urlconfs.value
            logger.debug("<<< Exiting set_urlconf(urlconf_name=%s)", urlconf_name)


def get_urlconf(default=None):
    """
    Return the root URLconf to use for the current thread or asyncio task if it
    has been changed from the default one.
    """
    logger.debug(">>> Entering get_urlconf(default=%s)", default)
    logger.debug("<<< Exiting get_urlconf(default=%s)", default)
    return getattr(_urlconfs, "value", default)


def is_valid_path(path, urlconf=None):
    """
    Return the ResolverMatch if the given path resolves against the default URL
    resolver, False otherwise. This is a convenience method to make working
    with "is this a match?" cases easier, avoiding try...except blocks.
    """
    logger.debug(">>> Entering is_valid_path(path=%s,urlconf=%s)", path, urlconf)
    try:
        logger.error("Exception in is_valid_path(path=%s,urlconf=%s)", path, urlconf, exc_info=True)
        return resolve(path, urlconf)
    except Resolver404:
        logger.debug("<<< Exiting is_valid_path(path=%s,urlconf=%s)", path, urlconf)
        return False


def translate_url(url, lang_code):
    """
    Given a URL (absolute or relative), try to get its translated version in
    the `lang_code` language (either by i18n_patterns or by translated regex).
    Return the original URL if no translated version is found.
    """
    logger.debug(">>> Entering translate_url(url=%s,lang_code=%s)", url, lang_code)
    parsed = urlsplit(url)
    logger.debug("translate_url(url=%s,lang_code=%s): parsed → %s", url, lang_code, parsed)
    try:
        # URL may be encoded.
        match = resolve(unquote(parsed.path))
        logger.debug("translate_url(url=%s,lang_code=%s): match → %s", url, lang_code, match)
    except Resolver404:
        logger.error("Exception in translate_url(url=%s,lang_code=%s)", url, lang_code, exc_info=True)
        pass
    else:
        to_be_reversed = (
            "%s:%s" % (match.namespace, match.url_name)
            if match.namespace
            else match.url_name
        )
        with override(lang_code):
            try:
                url = reverse(to_be_reversed, args=match.args, kwargs=match.kwargs)
            except NoReverseMatch:
                pass
            else:
                url = urlunsplit(
                    (parsed.scheme, parsed.netloc, url, parsed.query, parsed.fragment)
                )
    logger.debug("<<< Exiting translate_url(url=%s,lang_code=%s)", url, lang_code)
    return url
