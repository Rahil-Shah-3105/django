"""Functions for use in URLsconfs."""

from functools import partial
from importlib import import_module

from django.core.exceptions import ImproperlyConfigured

from .resolvers import (
    LocalePrefixPattern,
    RegexPattern,
    RoutePattern,
    URLPattern,
    URLResolver,
)
import logging
logger = logging.getLogger("django.contrib.auth")


def include(arg, namespace=None):
    logger.debug(">>> Entering include(arg=%s,namespace=%s)", arg, namespace)
    app_name = None
    logger.debug("include(arg=%s,namespace=%s): app_name → %s", arg, namespace, app_name)
    if isinstance(arg, tuple):
        # Callable returning a namespace hint.
        try:
            urlconf_module, app_name = arg
        except ValueError:
            logger.error("Exception in include(arg=%s,namespace=%s)", arg, namespace, exc_info=True)
            if namespace:
                raise ImproperlyConfigured(
                    "Cannot override the namespace for a dynamic module that "
                    "provides a namespace."
                )
            raise ImproperlyConfigured(
                "Passing a %d-tuple to include() is not supported. Pass a "
                "2-tuple containing the list of patterns and app_name, and "
                "provide the namespace argument to include() instead." % len(arg)
            )
    else:
        # No namespace hint - use manually provided namespace.
        urlconf_module = arg
        logger.debug("include(arg=%s,namespace=%s): urlconf_module → %s", arg, namespace, urlconf_module)

    if isinstance(urlconf_module, str):
        urlconf_module = import_module(urlconf_module)
    patterns = getattr(urlconf_module, "urlpatterns", urlconf_module)
    logger.debug("include(arg=%s,namespace=%s): patterns → %s", arg, namespace, patterns)
    app_name = getattr(urlconf_module, "app_name", app_name)
    if namespace and not app_name:
        raise ImproperlyConfigured(
            "Specifying a namespace in include() without providing an app_name "
            "is not supported. Set the app_name attribute in the included "
            "module, or pass a 2-tuple containing the list of patterns and "
            "app_name instead.",
        )
    namespace = namespace or app_name
    # Make sure the patterns can be iterated through (without this, some
    # testcases will break).
    if isinstance(patterns, (list, tuple)):
        for url_pattern in patterns:
            pattern = getattr(url_pattern, "pattern", None)
            logger.debug("include(arg=%s,namespace=%s): pattern → %s", arg, namespace, pattern)
            if isinstance(pattern, LocalePrefixPattern):
                raise ImproperlyConfigured(
                    "Using i18n_patterns in an included URLconf is not allowed."
                )
    logger.debug("<<< Exiting include(arg=%s,namespace=%s)", arg, namespace)
    return (urlconf_module, app_name, namespace)


def _path(route, view, kwargs=None, name=None, Pattern=None):
    logger.debug(">>> Entering _path(route=%s,view=%s,kwargs=%s,name=%s,Pattern=%s)", route, view, kwargs, name, Pattern)
    from django.views import View

    if kwargs is not None and not isinstance(kwargs, dict):
        raise TypeError(
            f"kwargs argument must be a dict, but got {kwargs.__class__.__name__}."
        )
    if isinstance(view, (list, tuple)):
        logger.debug("_path(route=%s,view=%s,kwargs=%s,name=%s,Pattern=%s): namespace → %s", route, view, kwargs, name, Pattern, namespace)
        # For include(...) processing.
        pattern = Pattern(route, is_endpoint=False)
        logger.debug("_path(route=%s,view=%s,kwargs=%s,name=%s,Pattern=%s): pattern → %s", route, view, kwargs, name, Pattern, pattern)
        logger.debug("_path(route=%s,view=%s,kwargs=%s,name=%s,Pattern=%s): app_name → %s", route, view, kwargs, name, Pattern, app_name)
        urlconf_module, app_name, namespace = view
        return URLResolver(
            pattern,
            urlconf_module,
            kwargs,
            app_name=app_name,
            namespace=namespace,
        )
    elif callable(view):
        pattern = Pattern(route, name=name, is_endpoint=True)
        logger.debug("<<< Exiting _path(route=%s,view=%s,kwargs=%s,name=%s,Pattern=%s)", route, view, kwargs, name, Pattern)
        return URLPattern(pattern, view, kwargs, name)
    elif isinstance(view, View):
        view_cls_name = view.__class__.__name__
        logger.debug("_path(route=%s,view=%s,kwargs=%s,name=%s,Pattern=%s): view_cls_name → %s", route, view, kwargs, name, Pattern, view_cls_name)
        raise TypeError(
            f"view must be a callable, pass {view_cls_name}.as_view(), not "
            f"{view_cls_name}()."
        )
    else:
        raise TypeError(
            "view must be a callable or a list/tuple in the case of include()."
        )


path = partial(_path, Pattern=RoutePattern)
re_path = partial(_path, Pattern=RegexPattern)
