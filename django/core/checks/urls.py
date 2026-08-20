from collections import Counter

from django.conf import settings
from django.core.exceptions import ViewDoesNotExist
from django.utils.inspect import signature

from . import Error, Tags, Warning, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.urls)
def check_url_config(app_configs, **kwargs):
    logger.debug(">>> Entering check_url_config(app_configs=%s)", app_configs)
    if getattr(settings, "ROOT_URLCONF", None):
        from django.urls import get_resolver

        resolver = get_resolver()
        logger.debug("check_url_config(app_configs=%s): resolver → %s", app_configs, resolver)
        return check_resolver(resolver)
    logger.debug("<<< Exiting check_url_config(app_configs=%s)", app_configs)
    return []


def check_resolver(resolver):
    """
    Recursively check the resolver.
    """
    logger.debug(">>> Entering check_resolver(resolver=%s)", resolver)
    check_method = getattr(resolver, "check", None)
    logger.debug("check_resolver(resolver=%s): check_method → %s", resolver, check_method)
    if check_method is not None:
        return check_method()
    elif not hasattr(resolver, "resolve"):
        return get_warning_for_invalid_pattern(resolver)
    else:
        logger.debug("<<< Exiting check_resolver(resolver=%s)", resolver)
        return []


@register(Tags.urls)
def check_url_namespaces_unique(app_configs, **kwargs):
    """
    Warn if URL namespaces used in applications aren't unique.
    """
    logger.debug(">>> Entering check_url_namespaces_unique(app_configs=%s)", app_configs)
    if not getattr(settings, "ROOT_URLCONF", None):
        return []

    from django.urls import get_resolver

    resolver = get_resolver()
    logger.debug("check_url_namespaces_unique(app_configs=%s): resolver → %s", app_configs, resolver)
    all_namespaces = _load_all_namespaces(resolver)
    logger.debug("check_url_namespaces_unique(app_configs=%s): all_namespaces → %s", app_configs, all_namespaces)
    counter = Counter(all_namespaces)
    logger.debug("check_url_namespaces_unique(app_configs=%s): counter → %s", app_configs, counter)
    non_unique_namespaces = [n for n, count in counter.items() if count > 1]
    logger.debug("check_url_namespaces_unique(app_configs=%s): non_unique_namespaces → %s", app_configs, non_unique_namespaces)
    errors = []
    logger.debug("check_url_namespaces_unique(app_configs=%s): errors → %s", app_configs, errors)
    for namespace in non_unique_namespaces:
        errors.append(
            Warning(
                "URL namespace '{}' isn't unique. You may not be able to reverse "
                "all URLs in this namespace".format(namespace),
                id="urls.W005",
            )
        )
    logger.debug("<<< Exiting check_url_namespaces_unique(app_configs=%s)", app_configs)
    return errors


def _load_all_namespaces(resolver, parents=()):
    """
    Recursively load all namespaces from URL patterns.
    """
    logger.debug(">>> Entering _load_all_namespaces(resolver=%s,parents=%s)", resolver, parents)
    url_patterns = getattr(resolver, "url_patterns", [])
    logger.debug("_load_all_namespaces(resolver=%s,parents=%s): url_patterns → %s", resolver, parents, url_patterns)
    namespaces = [
        ":".join([*parents, url.namespace])
        for url in url_patterns
        if getattr(url, "namespace", None) is not None
    ]
    for pattern in url_patterns:
        namespace = getattr(pattern, "namespace", None)
        logger.debug("_load_all_namespaces(resolver=%s,parents=%s): namespace → %s", resolver, parents, namespace)
        current = parents
        logger.debug("_load_all_namespaces(resolver=%s,parents=%s): current → %s", resolver, parents, current)
        if namespace is not None:
            current += (namespace,)
        namespaces.extend(_load_all_namespaces(pattern, current))
    logger.debug("<<< Exiting _load_all_namespaces(resolver=%s,parents=%s)", resolver, parents)
    return namespaces


def get_warning_for_invalid_pattern(pattern):
    """
    Return a list containing a warning that the pattern is invalid.

    describe_pattern() cannot be used here, because we cannot rely on the
    urlpattern having regex or name attributes.
    """
    logger.debug(">>> Entering get_warning_for_invalid_pattern(pattern=%s)", pattern)
    logger.debug("get_warning_for_invalid_pattern(pattern=%s): hint → %s", pattern, hint)
    if isinstance(pattern, str):
        hint = (
            "Try removing the string '{}'. The list of urlpatterns should not "
            "have a prefix string as the first element.".format(pattern)
        )
    elif isinstance(pattern, tuple):
        hint = "Try using path() instead of a tuple."
    else:
        hint = None

        logger.debug("<<< Exiting get_warning_for_invalid_pattern(pattern=%s)", pattern)
    return [
        Error(
            "Your URL pattern {!r} is invalid. Ensure that urlpatterns is a list "
            "of path() and/or re_path() instances.".format(pattern),
            hint=hint,
            id="urls.E004",
        )
    ]


@register(Tags.urls)
def check_url_settings(app_configs, **kwargs):
    logger.debug(">>> Entering check_url_settings(app_configs=%s)", app_configs)
    errors = []
    logger.debug("check_url_settings(app_configs=%s): errors → %s", app_configs, errors)
    for name in ("STATIC_URL", "MEDIA_URL"):
        value = getattr(settings, name)
        logger.debug("check_url_settings(app_configs=%s): value → %s", app_configs, value)
        if value and not value.endswith("/"):
            errors.append(E006(name))
    logger.debug("<<< Exiting check_url_settings(app_configs=%s)", app_configs)
    return errors


def E006(name):
    logger.debug(">>> Entering E006(name=%s)", name)
    logger.debug("<<< Exiting E006(name=%s)", name)
    return Error(
        "The {} setting must end with a slash.".format(name),
        id="urls.E006",
    )


@register(Tags.urls)
def check_custom_error_handlers(app_configs, **kwargs):
    logger.debug(">>> Entering check_custom_error_handlers(app_configs=%s)", app_configs)
    if not getattr(settings, "ROOT_URLCONF", None):
        return []

    from django.urls import get_resolver

    resolver = get_resolver()
    logger.debug("check_custom_error_handlers(app_configs=%s): resolver → %s", app_configs, resolver)

    errors = []
    logger.debug("check_custom_error_handlers(app_configs=%s): errors → %s", app_configs, errors)
    # All handlers take (request, exception) arguments except handler500
    # which takes (request).
    for status_code, num_parameters in [(400, 2), (403, 2), (404, 2), (500, 1)]:
        try:
            logger.debug("check_custom_error_handlers(app_configs=%s): msg → %s", app_configs, msg)
            logger.debug("check_custom_error_handlers(app_configs=%s): path → %s", app_configs, path)
            handler = resolver.resolve_error_handler(status_code)
            logger.debug("check_custom_error_handlers(app_configs=%s): handler → %s", app_configs, handler)
        except (ImportError, ViewDoesNotExist) as e:
            logger.error("Exception in check_custom_error_handlers(app_configs=%s): %s", app_configs, str(e), exc_info=True)
            path = getattr(resolver.urlconf_module, "handler%s" % status_code)
            msg = (
                "The custom handler{status_code} view '{path}' could not be "
                "imported."
            ).format(status_code=status_code, path=path)
            errors.append(Error(msg, hint=str(e), id="urls.E008"))
            continue
        args = [None] * num_parameters
        logger.debug("check_custom_error_handlers(app_configs=%s): args → %s", app_configs, args)
        logger.debug("check_custom_error_handlers(app_configs=%s): status_code → %s", app_configs, status_code)
        try:
            signature(handler).bind(*args)
        except TypeError:
            msg = (
                "The custom handler{status_code} view '{path}' does not "
                "take the correct number of arguments ({args})."
            ).format(
                status_code=status_code,
                path=handler.__module__ + "." + handler.__qualname__,
                args="request, exception" if num_parameters == 2 else "request",
            )
            errors.append(Error(msg, id="urls.E007"))
    logger.debug("<<< Exiting check_custom_error_handlers(app_configs=%s)", app_configs)
    return errors
