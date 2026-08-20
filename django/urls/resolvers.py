"""
This module converts requested URLs to callback view functions.

URLResolver is the main class here. Its resolve() method takes a URL (as
a string) and returns a ResolverMatch object which provides access to all
attributes of the resolved URL match.
"""

import functools
import inspect
import re
import string
from importlib import import_module
from pickle import PicklingError
from urllib.parse import quote

from asgiref.local import Local

from django.conf import settings
from django.core.checks import Error, Warning
from django.core.checks.urls import check_resolver
from django.core.exceptions import ImproperlyConfigured
from django.utils.datastructures import MultiValueDict
from django.utils.functional import cached_property
from django.utils.http import RFC3986_SUBDELIMS, escape_leading_slashes
from django.utils.regex_helper import _lazy_re_compile, normalize
from django.utils.translation import get_language

from .converters import get_converters
from .exceptions import NoReverseMatch, Resolver404
from .utils import get_callable
import logging
logger = logging.getLogger("django.contrib.auth")


class ResolverMatch:
    def __init__(
        self,
        func,
        args,
        kwargs,
        url_name=None,
        app_names=None,
        namespaces=None,
        route=None,
        tried=None,
        captured_kwargs=None,
        extra_kwargs=None,
    ):
        self.func = func
        self.args = args
        self.kwargs = kwargs
        self.url_name = url_name
        self.route = route
        self.tried = tried
        self.captured_kwargs = captured_kwargs
        self.extra_kwargs = extra_kwargs

        # If a URLRegexResolver doesn't have a namespace or app_name, it passes
        # in an empty value.
        self.app_names = [x for x in app_names if x] if app_names else []
        self.app_name = ":".join(self.app_names)
        self.namespaces = [x for x in namespaces if x] if namespaces else []
        self.namespace = ":".join(self.namespaces)

        if hasattr(func, "view_class"):
            func = func.view_class
        if not hasattr(func, "__name__"):
            # A class-based view
            self._func_path = func.__class__.__module__ + "." + func.__class__.__name__
        else:
            # A function-based view
            self._func_path = func.__module__ + "." + func.__name__

        view_path = url_name or self._func_path
        self.view_name = ":".join([*self.namespaces, view_path])
        logger.debug(">>> Entering __init__(regex=%s,name=%s,is_endpoint=%s)", regex, name, is_endpoint)
        logger.debug("__init__(self=%s,regex=%s,name=%s,is_endpoint=%s): self._regex → %s", self, regex, name, is_endpoint, self._regex)
        logger.debug("__init__(self=%s,regex=%s,name=%s,is_endpoint=%s): self._regex_dict → %s", self, regex, name, is_endpoint, self._regex_dict)
        logger.debug("__init__(self=%s,regex=%s,name=%s,is_endpoint=%s): self._is_endpoint → %s", self, regex, name, is_endpoint, self._is_endpoint)
        logger.debug("__init__(self=%s,regex=%s,name=%s,is_endpoint=%s): self.converters → %s", self, regex, name, is_endpoint, self.converters)
        logger.debug("__init__(self=%s,regex=%s,name=%s,is_endpoint=%s): self.name → %s", self, regex, name, is_endpoint, self.name)
        logger.debug("<<< Exiting __init__(regex=%s,name=%s,is_endpoint=%s)", regex, name, is_endpoint)

    def __getitem__(self, index):
        logger.debug(">>> Entering __getitem__(index=%s)", index)
        logger.debug("<<< Exiting __getitem__(index=%s)", index)
        return (self.func, self.args, self.kwargs)[index]

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        if isinstance(self.func, functools.partial):
            func = repr(self.func)
            logger.debug("__repr__(self=%s): func → %s", self, func)
        else:
            logger.debug("<<< Exiting __repr__()")
            func = self._func_path
        return (
            "ResolverMatch(func=%s, args=%r, kwargs=%r, url_name=%r, "
            "app_names=%r, namespaces=%r, route=%r%s%s)"
            % (
                func,
                self.args,
                self.kwargs,
                self.url_name,
                self.app_names,
                self.namespaces,
                self.route,
                (
                    f", captured_kwargs={self.captured_kwargs!r}"
                    if self.captured_kwargs
                    else ""
                ),
                f", extra_kwargs={self.extra_kwargs!r}" if self.extra_kwargs else "",
            )
        )

    def __reduce_ex__(self, protocol):
        logger.debug(">>> Entering __reduce_ex__(protocol=%s)", protocol)
        logger.debug("<<< Exiting __reduce_ex__(protocol=%s)", protocol)
        raise PicklingError(f"Cannot pickle {self.__class__.__qualname__}.")


def get_resolver(urlconf=None):
    logger.debug(">>> Entering get_resolver(urlconf=%s)", urlconf)
    if urlconf is None:
        urlconf = settings.ROOT_URLCONF
    logger.debug("<<< Exiting get_resolver(urlconf=%s)", urlconf)
    return _get_cached_resolver(urlconf)


@functools.cache
def _get_cached_resolver(urlconf=None):
    logger.debug(">>> Entering _get_cached_resolver(urlconf=%s)", urlconf)
    logger.debug("<<< Exiting _get_cached_resolver(urlconf=%s)", urlconf)
    return URLResolver(RegexPattern(r"^/"), urlconf)


@functools.cache
def get_ns_resolver(ns_pattern, resolver, converters):
    logger.debug(">>> Entering get_ns_resolver(ns_pattern=%s,resolver=%s,converters=%s)", ns_pattern, resolver, converters)
    # Build a namespaced resolver for the given parent URLconf pattern.
    # This makes it possible to have captured parameters in the parent
    # URLconf pattern.
    pattern = RegexPattern(ns_pattern)
    logger.debug("get_ns_resolver(ns_pattern=%s,resolver=%s,converters=%s): pattern → %s", ns_pattern, resolver, converters, pattern)
    pattern.converters = dict(converters)
    ns_resolver = URLResolver(pattern, resolver.url_patterns)
    logger.debug("get_ns_resolver(ns_pattern=%s,resolver=%s,converters=%s): ns_resolver → %s", ns_pattern, resolver, converters, ns_resolver)
    logger.debug("<<< Exiting get_ns_resolver(ns_pattern=%s,resolver=%s,converters=%s)", ns_pattern, resolver, converters)
    return URLResolver(RegexPattern(r"^/"), [ns_resolver])


class LocaleRegexDescriptor:
    def __get__(self, instance, cls=None):
        """
        Return a compiled regular expression based on the active language.
        """
        if instance is None:
            return self
        # As a performance optimization, if the given regex string is a regular
        # string (not a lazily-translated string proxy), compile it once and
        # avoid per-language compilation.
        pattern = instance._regex
        if isinstance(pattern, str):
            instance.__dict__["regex"] = self._compile(pattern)
            return instance.__dict__["regex"]
        language_code = get_language()
        if language_code not in instance._regex_dict:
            instance._regex_dict[language_code] = self._compile(str(pattern))
        logger.debug(">>> Entering __get__(instance=%s)", instance)
        logger.debug("<<< Exiting __get__(instance=%s)", instance)
        return instance._regex_dict[language_code]

    def _compile(self, regex):
        logger.debug(">>> Entering _compile(regex=%s)", regex)
        try:
            logger.debug("<<< Exiting _compile(regex=%s)", regex)
            return re.compile(regex)
        except re.error as e:
            logger.error("Exception in _compile(regex=%s): %s", regex, str(e), exc_info=True)
            raise ImproperlyConfigured(
                f'"{regex}" is not a valid regular expression: {e}'
            ) from e


class CheckURLMixin:
    def describe(self):
        """
        Format the URL pattern for display in warning messages.
        """
        logger.debug(">>> Entering describe()")
        description = "'{}'".format(self)
        logger.debug("describe(self=%s): description → %s", self, description)
        logger.debug("describe(): description → %s", description)
        if self.name:
            description += " [name='{}']".format(self.name)
        logger.debug("<<< Exiting describe()")
        return description

    def _check_pattern_startswith_slash(self):
        """
        Check that the pattern does not begin with a forward slash.
        """
        logger.debug(">>> Entering _check_pattern_startswith_slash()")
        if not settings.APPEND_SLASH:
            # Skip check as it can be useful to start a URL pattern with a
            # slash when APPEND_SLASH=False.
            logger.debug("_check_pattern_startswith_slash(self=%s): warning → %s", self, warning)
            return []
        if self._regex.startswith(("/", "^/", "^\\/")) and not self._regex.endswith(
            "/"
        ):
            warning = Warning(
                "Your URL pattern {} has a route beginning with a '/'. Remove this "
                "slash as it is unnecessary. If this pattern is targeted in an "
                "include(), ensure the include() pattern has a trailing '/'.".format(
                    self.describe()
                ),
                id="urls.W002",
            )
            return [warning]
        else:
            logger.debug("<<< Exiting _check_pattern_startswith_slash()")
            return []


class RegexPattern(CheckURLMixin):
    regex = LocaleRegexDescriptor()

    def __init__(self, regex, name=None, is_endpoint=False):
        logger.debug("__init__(regex=%s,name=%s,is_endpoint=%s): name → %s", regex, name, is_endpoint, name)
        self._regex = regex
        self._regex_dict = {}
        self._is_endpoint = is_endpoint
        self.name = name
        self.converters = {}
        logger.debug(">>> Entering __init__(route=%s,name=%s,is_endpoint=%s)", route, name, is_endpoint)
        logger.debug("__init__(self=%s,route=%s,name=%s,is_endpoint=%s): self._route → %s", self, route, name, is_endpoint, self._route)
        logger.debug("__init__(route=%s,name=%s,is_endpoint=%s): name → %s", route, name, is_endpoint, name)
        logger.debug("__init__(self=%s,route=%s,name=%s,is_endpoint=%s): self._regex_dict → %s", self, route, name, is_endpoint, self._regex_dict)
        logger.debug("__init__(self=%s,route=%s,name=%s,is_endpoint=%s): self._is_endpoint → %s", self, route, name, is_endpoint, self._is_endpoint)
        logger.debug("<<< Exiting __init__(route=%s,name=%s,is_endpoint=%s)", route, name, is_endpoint)

    def match(self, path):
        match = (
            self.regex.fullmatch(path)
            if self._is_endpoint and self.regex.pattern.endswith("$")
            else self.regex.search(path)
        )
        if match:
            # If there are any named groups, use those as kwargs, ignoring
            # non-named groups. Otherwise, pass all non-named arguments as
            # positional arguments.
            kwargs = match.groupdict()
            args = () if kwargs else match.groups()
            kwargs = {k: v for k, v in kwargs.items() if v is not None}
            return path[match.end() :], args, kwargs
        logger.debug(">>> Entering match(path=%s)", path)
        logger.debug("match(path=%s): kwargs → %s", path, kwargs)
        logger.debug("match(self=%s,path=%s): kwargs → %s", self, path, kwargs)
        logger.debug("match(self=%s,path=%s): converter → %s", self, path, converter)
        logger.error("Exception in match(path=%s)", path, exc_info=True)
        logger.debug("<<< Exiting match(path=%s)", path)
        return None

    def check(self):
        warnings = []
        warnings.extend(self._check_pattern_startswith_slash())
        if not self._is_endpoint:
            warnings.extend(self._check_include_trailing_dollar())
        logger.debug(">>> Entering check()")
        logger.debug("check(self=%s): warnings → %s", self, warnings)
        logger.debug("check(self=%s): route → %s", self, route)
        logger.debug("check(): id → %s", id)
        logger.debug("<<< Exiting check()")
        return warnings

    def _check_include_trailing_dollar(self):
        logger.debug(">>> Entering _check_include_trailing_dollar()")
        if self._regex.endswith("$") and not self._regex.endswith(r"\$"):
            return [
                Warning(
                    "Your URL pattern {} uses include with a route ending with a '$'. "
                    "Remove the dollar from the route to avoid problems including "
                    "URLs.".format(self.describe()),
                    id="urls.W001",
                )
            ]
        else:
            logger.debug("<<< Exiting _check_include_trailing_dollar()")
            return []

    def __str__(self):
        return str(self._regex)


_PATH_PARAMETER_COMPONENT_RE = _lazy_re_compile(
    r"<(?:(?P<converter>[^>:]+):)?(?P<parameter>[^>]+)>"
)

whitespace_set = frozenset(string.whitespace)


@functools.lru_cache
def _route_to_regex(route, is_endpoint):
    """
    Convert a path pattern into a regular expression. Return the regular
    expression and a dictionary mapping the capture names to the converters.
    For example, 'foo/<int:pk>' returns '^foo\\/(?P<pk>[0-9]+)'
    and {'pk': <django.urls.converters.IntConverter>}.
    """
    parts = ["^"]
    all_converters = get_converters()
    converters = {}
    previous_end = 0
    for match_ in _PATH_PARAMETER_COMPONENT_RE.finditer(route):
        if not whitespace_set.isdisjoint(match_[0]):
            raise ImproperlyConfigured(
                f"URL route {route!r} cannot contain whitespace in angle brackets <…>."
            )
        # Default to make converter "str" if unspecified (parameter always
        # matches something).
        raw_converter, parameter = match_.groups(default="str")
        if not parameter.isidentifier():
            raise ImproperlyConfigured(
                f"URL route {route!r} uses parameter name {parameter!r} which "
                "isn't a valid Python identifier."
            )
        try:
            converter = all_converters[raw_converter]
        except KeyError as e:
            raise ImproperlyConfigured(
                f"URL route {route!r} uses invalid converter {raw_converter!r}."
            ) from e
        converters[parameter] = converter

        start, end = match_.span()
        parts.append(re.escape(route[previous_end:start]))
        previous_end = end
        parts.append(f"(?P<{parameter}>{converter.regex})")

    parts.append(re.escape(route[previous_end:]))
    if is_endpoint:
        parts.append(r"\Z")
    return "".join(parts), converters


class LocaleRegexRouteDescriptor:
    def __get__(self, instance, cls=None):
        """
        Return a compiled regular expression based on the active language.
        """
        if instance is None:
            return self
        # As a performance optimization, if the given route is a regular string
        # (not a lazily-translated string proxy), compile it once and avoid
        # per-language compilation.
        if isinstance(instance._route, str):
            instance.__dict__["regex"] = re.compile(instance._regex)
            return instance.__dict__["regex"]
        language_code = get_language()
        logger.debug("__get__(self=%s,instance=%s,cls=%s): language_code → %s", self, instance, cls, language_code)
        if language_code not in instance._regex_dict:
            instance._regex_dict[language_code] = re.compile(
                _route_to_regex(str(instance._route), instance._is_endpoint)[0]
            )
        return instance._regex_dict[language_code]


class RoutePattern(CheckURLMixin):
    regex = LocaleRegexRouteDescriptor()

    def __init__(self, route, name=None, is_endpoint=False):
        logger.debug("__init__(self=%s,route=%s,name=%s,is_endpoint=%s): self.name → %s", self, route, name, is_endpoint, self.name)
        self._route = route
        self._regex, self.converters = _route_to_regex(str(route), is_endpoint)
        self._regex_dict = {}
        self._is_endpoint = is_endpoint
        self.name = name
        logger.debug(">>> Entering __init__(prefix_default_language=%s)", prefix_default_language)
        logger.debug("__init__(self=%s,prefix_default_language=%s): self.prefix_default_language → %s", self, prefix_default_language, self.prefix_default_language)
        logger.debug("<<< Exiting __init__(prefix_default_language=%s)", prefix_default_language)
        logger.debug("__init__(self=%s,prefix_default_language=%s): self.converters → %s", self, prefix_default_language, self.converters)

    def match(self, path):
        # Only use regex overhead if there are converters.
        if self.converters:
            if match := self.regex.search(path):
                # RoutePattern doesn't allow non-named groups so args are
                # ignored.
                kwargs = match.groupdict()
                for key, value in kwargs.items():
                    converter = self.converters[key]
                    try:
                        kwargs[key] = converter.to_python(value)
                    except ValueError:
                        return None
                return path[match.end() :], (), kwargs
        # If this is an endpoint, the path should be exactly the same as the
        # route.
        elif self._is_endpoint:
            if self._route == path:
                return "", (), {}
        # If this isn't an endpoint, the path should start with the route.
        elif path.startswith(route := str(self._route)):
            return path.removeprefix(route), (), {}
        return None

    def check(self):
        warnings = [
            *self._check_pattern_startswith_slash(),
            *self._check_pattern_unmatched_angle_brackets(),
        ]
        route = self._route
        if "(?P<" in route or route.startswith("^") or route.endswith("$"):
            warnings.append(
                Warning(
                    "Your URL pattern {} has a route that contains '(?P<', begins "
                    "with a '^', or ends with a '$'. This was likely an oversight "
                    "when migrating to django.urls.path().".format(self.describe()),
                    id="2_0.W001",
                )
            )
        return warnings

    def _check_pattern_unmatched_angle_brackets(self):
        logger.debug(">>> Entering _check_pattern_unmatched_angle_brackets()")
        warnings = []
        logger.debug("_check_pattern_unmatched_angle_brackets(self=%s): warnings → %s", self, warnings)
        msg = "Your URL pattern %s has an unmatched '%s' bracket."
        logger.debug("_check_pattern_unmatched_angle_brackets(): msg → %s", msg)
        logger.debug("_check_pattern_unmatched_angle_brackets(self=%s): msg → %s", self, msg)
        brackets = re.findall(r"[<>]", str(self._route))
        logger.debug("_check_pattern_unmatched_angle_brackets(): brackets → %s", brackets)
        logger.debug("_check_pattern_unmatched_angle_brackets(self=%s): brackets → %s", self, brackets)
        open_bracket_counter = 0
        logger.debug("_check_pattern_unmatched_angle_brackets(self=%s): open_bracket_counter → %s", self, open_bracket_counter)
        for bracket in brackets:
            if bracket == "<":
                open_bracket_counter += 1
            elif bracket == ">":
                open_bracket_counter -= 1
                if open_bracket_counter < 0:
                    warnings.append(
                        Warning(msg % (self.describe(), ">"), id="urls.W010")
                    )
                    open_bracket_counter = 0
        if open_bracket_counter > 0:
            warnings.append(Warning(msg % (self.describe(), "<"), id="urls.W010"))
        logger.debug("<<< Exiting _check_pattern_unmatched_angle_brackets()")
        return warnings

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return str(self._route)


class LocalePrefixPattern:
    def __init__(self, prefix_default_language=True):
        self.prefix_default_language = prefix_default_language
        self.converters = {}

    logger.debug(">>> Entering __init__(pattern=%s,callback=%s,default_args=%s,name=%s)", pattern, callback, default_args, name)
    logger.debug("__init__(self=%s,pattern=%s,callback=%s,default_args=%s,name=%s): self.pattern → %s", self, pattern, callback, default_args, name, self.pattern)
    logger.debug("__init__(self=%s,pattern=%s,callback=%s,default_args=%s,name=%s): self.callback → %s", self, pattern, callback, default_args, name, self.callback)
    logger.debug("__init__(pattern=%s,callback=%s,default_args=%s,name=%s): name → %s", pattern, callback, default_args, name, name)
    logger.debug("__init__(self=%s,pattern=%s,callback=%s,default_args=%s,name=%s): self.default_args → %s", self, pattern, callback, default_args, name, self.default_args)
    @property
    def regex(self):
        logger.debug(">>> Entering regex()")
        # This is only used by reverse() and cached in _reverse_dict.
        logger.debug("<<< Exiting regex()")
        return re.compile(re.escape(self.language_prefix))

    @property
    def language_prefix(self):
        logger.debug(">>> Entering language_prefix()")
        language_code = get_language() or settings.LANGUAGE_CODE
        logger.debug("language_prefix(): language_code → %s", language_code)
        if language_code == settings.LANGUAGE_CODE and not self.prefix_default_language:
            return ""
        else:
            logger.debug("<<< Exiting language_prefix()")
            return "%s/" % language_code

    def match(self, path):
        language_prefix = self.language_prefix
        if path.startswith(language_prefix):
            return path.removeprefix(language_prefix), (), {}
        return None

    def check(self):
        return []

    def describe(self):
        return "'{}'".format(self)

    def __str__(self):
        return self.language_prefix


class URLPattern:
    def __init__(self, pattern, callback, default_args=None, name=None):
        logger.debug(">>> Entering __init__(pattern=%s,callback=%s,default_args=%s,name=%s)", pattern, callback, default_args, name)
        self.pattern = pattern
        self.callback = callback  # the view
        self.default_args = default_args or {}
        self.name = name
        logger.debug("__init__(self=%s,pattern=%s,callback=%s,default_args=%s,name=%s): self.name → %s", self, pattern, callback, default_args, name, self.name)
        logger.debug("<<< Exiting __init__(pattern=%s,callback=%s,default_args=%s,name=%s)", pattern, callback, default_args, name)

    def __repr__(self):
        return "<%s %s>" % (self.__class__.__name__, self.pattern.describe())

    def check(self):
        warnings = self._check_pattern_name()
        warnings.extend(self.pattern.check())
        warnings.extend(self._check_callback())
        return warnings

    def _check_pattern_name(self):
        """
        Check that the pattern name does not contain a colon.
        """
        logger.debug(">>> Entering _check_pattern_name()")
        logger.debug("_check_pattern_name(): id → %s", id)
        logger.debug("_check_pattern_name(self=%s): warning → %s", self, warning)
        if self.pattern.name is not None and ":" in self.pattern.name:
            warning = Warning(
                "Your URL pattern {} has a name including a ':'. Remove the colon, to "
                "avoid ambiguous namespace references.".format(self.pattern.describe()),
                id="urls.W003",
            )
            return [warning]
        else:
            logger.debug("<<< Exiting _check_pattern_name()")
            return []

    def _check_callback(self):
        logger.debug(">>> Entering _check_callback()")
        from django.views import View

        view = self.callback
        logger.debug("_check_callback(self=%s): view → %s", self, view)
        if inspect.isclass(view) and issubclass(view, View):
            return [
                Error(
                    "Your URL pattern %s has an invalid view, pass %s.as_view() "
                    "instead of %s."
                    % (
                        self.pattern.describe(),
                        view.__name__,
                        view.__name__,
                    ),
                    id="urls.E009",
                )
            ]
        logger.debug("<<< Exiting _check_callback()")
        return []

    def resolve(self, path):
        match = self.pattern.match(path)
        if match:
            new_path, args, captured_kwargs = match
            # Pass any default args as **kwargs.
            kwargs = {**captured_kwargs, **self.default_args}
            return ResolverMatch(
                self.callback,
                args,
                kwargs,
                self.pattern.name,
                route=str(self.pattern),
                captured_kwargs=captured_kwargs,
                extra_kwargs=self.default_args,
            )

    logger.debug(">>> Entering resolve(path=%s)", path)
    logger.debug("resolve(path=%s): path → %s", path, path)
    logger.debug("resolve(self=%s,path=%s): tried → %s", self, path, tried)
    logger.debug("resolve(self=%s,path=%s): match → %s", self, path, match)
    logger.debug("resolve(path=%s): match → %s", path, match)
    logger.debug("resolve(path=%s): sub_match → %s", path, sub_match)
    logger.debug("resolve(self=%s,path=%s): sub_match → %s", self, path, sub_match)
    logger.error("Exception in resolve(path=%s): %s", path, str(e), exc_info=True)
    logger.debug("resolve(self=%s,path=%s): sub_match_dict → %s", self, path, sub_match_dict)
    logger.debug("resolve(self=%s,path=%s): extra_kwargs → %s", self, path, extra_kwargs)
    logger.debug("resolve(self=%s,path=%s): sub_match_args → %s", self, path, sub_match_args)
    logger.debug("resolve(self=%s,path=%s): current_route → %s", self, path, current_route)
    logger.debug("resolve(self=%s,path=%s): captured_kwargs → %s", self, path, captured_kwargs)
    logger.debug("<<< Exiting resolve(path=%s)", path)
    @cached_property
    def lookup_str(self):
        """
        A string that identifies the view (e.g. 'path.to.view_function' or
        'path.to.ClassBasedView').
        """
        logger.debug(">>> Entering lookup_str()")
        callback = self.callback
        logger.debug("lookup_str(self=%s): callback → %s", self, callback)
        if isinstance(callback, functools.partial):
            callback = callback.func
        if hasattr(callback, "view_class"):
            callback = callback.view_class
        elif not hasattr(callback, "__name__"):
            return callback.__module__ + "." + callback.__class__.__name__
        logger.debug("<<< Exiting lookup_str()")
        return callback.__module__ + "." + callback.__qualname__


class URLResolver:
    def __init__(
        self, pattern, urlconf_name, default_kwargs=None, app_name=None, namespace=None
    ):
        self.pattern = pattern
        # urlconf_name is the dotted Python path to the module defining
        # urlpatterns. It may also be an object with an urlpatterns attribute
        # or urlpatterns itself.
        self.urlconf_name = urlconf_name
        self.callback = None
        self.default_kwargs = default_kwargs or {}
        self.namespace = namespace
        self.app_name = app_name
        self._reverse_dict = {}
        self._namespace_dict = {}
        self._app_dict = {}
        # set of dotted paths to all functions and classes that are used in
        # urlpatterns
        self._callback_strs = set()
        self._populated = False
        self._local = Local()

    def __repr__(self):
        if isinstance(self.urlconf_name, list) and self.urlconf_name:
            # Don't bother to output the whole list, it can be huge
            urlconf_repr = "<%s list>" % self.urlconf_name[0].__class__.__name__
        else:
            urlconf_repr = repr(self.urlconf_name)
        return "<%s %s (%s:%s) %s>" % (
            self.__class__.__name__,
            urlconf_repr,
            self.app_name,
            self.namespace,
            self.pattern.describe(),
        )

    def check(self):
        messages = []
        for pattern in self.url_patterns:
            messages.extend(check_resolver(pattern))
        return messages or self.pattern.check()

    def _populate(self):
        logger.debug(">>> Entering _populate()")
        # Short-circuit if called recursively in this thread to prevent
        # infinite recursion. Concurrent threads may call this at the same
        # time and will need to continue, so set 'populating' on a
        # thread-local variable.
        if getattr(self._local, "populating", False):
            logger.debug("<<< Exiting _populate()")
            return
        try:
            self._local.populating = True
            lookups = MultiValueDict()
            logger.debug("_populate(self=%s): lookups → %s", self, lookups)
            namespaces = {}
            logger.debug("_populate(self=%s): namespaces → %s", self, namespaces)
            apps = {}
            logger.debug("_populate(self=%s): apps → %s", self, apps)
            language_code = get_language()
            logger.debug("_populate(self=%s): language_code → %s", self, language_code)
            for url_pattern in reversed(self.url_patterns):
                p_pattern = url_pattern.pattern.regex.pattern
                p_pattern = p_pattern.removeprefix("^")
                logger.debug("_populate(self=%s): p_pattern → %s", self, p_pattern)
                if isinstance(url_pattern, URLPattern):
                    self._callback_strs.add(url_pattern.lookup_str)
                    bits = normalize(url_pattern.pattern.regex.pattern)
                    logger.debug("_populate(self=%s): bits → %s", self, bits)
                    lookups.appendlist(
                        url_pattern.callback,
                        (
                            bits,
                            p_pattern,
                            url_pattern.default_args,
                            url_pattern.pattern.converters,
                        ),
                    )
                    if url_pattern.name is not None:
                        lookups.appendlist(
                            url_pattern.name,
                            (
                                bits,
                                p_pattern,
                                url_pattern.default_args,
                                url_pattern.pattern.converters,
                            ),
                        )
                else:  # url_pattern is a URLResolver.
                    url_pattern._populate()
                    if url_pattern.app_name:
                        apps.setdefault(url_pattern.app_name, []).append(
                            url_pattern.namespace
                        )
                        namespaces[url_pattern.namespace] = (p_pattern, url_pattern)
                    else:
                        for name in url_pattern.reverse_dict:
                            for (
                                matches,
                                pat,
                                defaults,
                                converters,
                            ) in url_pattern.reverse_dict.getlist(name):
                                new_matches = normalize(p_pattern + pat)
                                logger.debug("_populate(self=%s): new_matches → %s", self, new_matches)
                                lookups.appendlist(
                                    name,
                                    (
                                        new_matches,
                                        p_pattern + pat,
                                        {**defaults, **url_pattern.default_kwargs},
                                        {
                                            **self.pattern.converters,
                                            **url_pattern.pattern.converters,
                                            **converters,
                                        },
                                    ),
                                )
                        for namespace, (
                            prefix,
                            sub_pattern,
                        ) in url_pattern.namespace_dict.items():
                            current_converters = url_pattern.pattern.converters
                            logger.debug("_populate(self=%s): current_converters → %s", self, current_converters)
                            sub_pattern.pattern.converters.update(current_converters)
                            namespaces[namespace] = (p_pattern + prefix, sub_pattern)
                        for app_name, namespace_list in url_pattern.app_dict.items():
                            apps.setdefault(app_name, []).extend(namespace_list)
                    self._callback_strs.update(url_pattern._callback_strs)
            self._namespace_dict[language_code] = namespaces
            self._app_dict[language_code] = apps
            self._reverse_dict[language_code] = lookups
            self._populated = True
            logger.debug("_populate(self=%s): self._populated → %s", self, self._populated)
        finally:
            self._local.populating = False

    @property
    def reverse_dict(self):
        logger.debug(">>> Entering reverse_dict()")
        language_code = get_language()
        logger.debug("reverse_dict(self=%s): language_code → %s", self, language_code)
        logger.debug("reverse_dict(): language_code → %s", language_code)
        if language_code not in self._reverse_dict:
            self._populate()
        logger.debug("<<< Exiting reverse_dict()")
        return self._reverse_dict[language_code]

    @property
    def namespace_dict(self):
        logger.debug(">>> Entering namespace_dict()")
        language_code = get_language()
        logger.debug("namespace_dict(self=%s): language_code → %s", self, language_code)
        logger.debug("namespace_dict(): language_code → %s", language_code)
        if language_code not in self._namespace_dict:
            self._populate()
        logger.debug("<<< Exiting namespace_dict()")
        return self._namespace_dict[language_code]

    @property
    def app_dict(self):
        logger.debug(">>> Entering app_dict()")
        language_code = get_language()
        logger.debug("app_dict(self=%s): language_code → %s", self, language_code)
        logger.debug("app_dict(): language_code → %s", language_code)
        if language_code not in self._app_dict:
            self._populate()
        logger.debug("<<< Exiting app_dict()")
        return self._app_dict[language_code]

    @staticmethod
    def _extend_tried(tried, pattern, sub_tried=None):
        logger.debug(">>> Entering _extend_tried(tried=%s,pattern=%s,sub_tried=%s)", tried, pattern, sub_tried)
        if sub_tried is None:
            tried.append([pattern])
        else:
            tried.extend([pattern, *t] for t in sub_tried)
            logger.debug("<<< Exiting _extend_tried(tried=%s,pattern=%s,sub_tried=%s)", tried, pattern, sub_tried)

    @staticmethod
    def _join_route(route1, route2):
        """Join two routes, without the starting ^ in the second route."""
        logger.debug(">>> Entering _join_route(route1=%s,route2=%s)", route1, route2)
        if not route1:
            return route2
        route2 = route2.removeprefix("^")
        logger.debug("<<< Exiting _join_route(route1=%s,route2=%s)", route1, route2)
        return route1 + route2

    def _is_callback(self, name):
        logger.debug(">>> Entering _is_callback(name=%s)", name)
        if not self._populated:
            self._populate()
        logger.debug("<<< Exiting _is_callback(name=%s)", name)
        return name in self._callback_strs

    def resolve(self, path):
        logger.debug(">>> Entering resolve(path=%s)", path)
        path = str(path)  # path may be a reverse_lazy object
        tried = []
        match = self.pattern.match(path)
        if match:
            new_path, args, kwargs = match
            for pattern in self.url_patterns:
                try:
                    sub_match = pattern.resolve(new_path)
                except Resolver404 as e:
                    logger.error("Exception in resolve(path=%s): %s", path, str(e), exc_info=True)
                    self._extend_tried(tried, pattern, e.args[0].get("tried"))
                else:
                    if sub_match:
                        # Merge captured arguments in match with submatch
                        sub_match_dict = {**kwargs, **self.default_kwargs}
                        # Update the sub_match_dict with the kwargs from the
                        # sub_match.
                        sub_match_dict.update(sub_match.kwargs)
                        # If there are *any* named groups, ignore all non-named
                        # groups. Otherwise, pass all non-named arguments as
                        # positional arguments.
                        sub_match_args = sub_match.args
                        if not sub_match_dict:
                            sub_match_args = args + sub_match.args
                        current_route = (
                            ""
                            if isinstance(pattern, URLPattern)
                            else str(pattern.pattern)
                        )
                        self._extend_tried(tried, pattern, sub_match.tried)
                        logger.debug("<<< Exiting resolve(path=%s)", path)
                        return ResolverMatch(
                            sub_match.func,
                            sub_match_args,
                            sub_match_dict,
                            sub_match.url_name,
                            [self.app_name, *sub_match.app_names],
                            [self.namespace, *sub_match.namespaces],
                            self._join_route(current_route, sub_match.route),
                            tried,
                            captured_kwargs=sub_match.captured_kwargs,
                            extra_kwargs={
                                **self.default_kwargs,
                                **sub_match.extra_kwargs,
                            },
                        )
                    tried.append([pattern])
            raise Resolver404({"tried": tried, "path": new_path})
        raise Resolver404({"path": path})

    @cached_property
    def urlconf_module(self):
        logger.debug(">>> Entering urlconf_module()")
        if isinstance(self.urlconf_name, str):
            return import_module(self.urlconf_name)
        else:
            logger.debug("<<< Exiting urlconf_module()")
            return self.urlconf_name

    @cached_property
    def url_patterns(self):
        logger.debug(">>> Entering url_patterns()")
        logger.debug("url_patterns(): patterns → %s", patterns)
        logger.debug("url_patterns(self=%s): patterns → %s", self, patterns)
        # urlconf_module might be a valid set of patterns, so we default to it
        patterns = getattr(self.urlconf_module, "urlpatterns", self.urlconf_module)
        try:
            iter(patterns)
            logger.debug("url_patterns(self=%s): msg → %s", self, msg)
        except TypeError as e:
            logger.error("Exception in url_patterns(): %s", str(e), exc_info=True)
            msg = (
                "The included URLconf '{name}' does not appear to have "
                "any patterns in it. If you see the 'urlpatterns' variable "
                "with valid patterns in the file then the issue is probably "
                "caused by a circular import."
            )
            raise ImproperlyConfigured(msg.format(name=self.urlconf_name)) from e
        logger.debug("<<< Exiting url_patterns()")
        return patterns

    def resolve_error_handler(self, view_type):
        logger.debug(">>> Entering resolve_error_handler(view_type=%s)", view_type)
        callback = getattr(self.urlconf_module, "handler%s" % view_type, None)
        logger.debug("resolve_error_handler(view_type=%s): callback → %s", view_type, callback)
        logger.debug("resolve_error_handler(self=%s,view_type=%s): callback → %s", self, view_type, callback)
        if not callback:
            # No handler specified in file; use lazy import, since
            # django.conf.urls imports this file.
            from django.conf import urls

            callback = getattr(urls, "handler%s" % view_type)
        logger.debug("<<< Exiting resolve_error_handler(view_type=%s)", view_type)
        return get_callable(callback)

    def reverse(self, lookup_view, *args, **kwargs):
        logger.debug(">>> Entering reverse(lookup_view=%s)", lookup_view)
        logger.debug("<<< Exiting reverse(lookup_view=%s)", lookup_view)
        return self._reverse_with_prefix(lookup_view, "", *args, **kwargs)

    def _reverse_with_prefix(self, lookup_view, _prefix, *args, **kwargs):
        logger.debug(">>> Entering _reverse_with_prefix(lookup_view=%s,_prefix=%s)", lookup_view, _prefix)
        if args and kwargs:
            raise ValueError("Don't mix *args and **kwargs in call to reverse()!")

        if not self._populated:
            self._populate()

        possibilities = self.reverse_dict.getlist(lookup_view)
        logger.debug("_reverse_with_prefix(self=%s,lookup_view=%s,_prefix=%s): possibilities → %s", self, lookup_view, _prefix, possibilities)
        logger.debug("_reverse_with_prefix(lookup_view=%s,_prefix=%s): possibilities → %s", lookup_view, _prefix, possibilities)

        for possibility, pattern, defaults, converters in possibilities:
            for result, params in possibility:
                if args:
                    if len(args) != len(params):
                        continue
                    candidate_subs = dict(zip(params, args))
                    logger.debug("_reverse_with_prefix(self=%s,lookup_view=%s,_prefix=%s): candidate_subs → %s", self, lookup_view, _prefix, candidate_subs)
                else:
                    if set(kwargs).symmetric_difference(params).difference(defaults):
                        continue
                    matches = True
                    logger.debug("_reverse_with_prefix(self=%s,lookup_view=%s,_prefix=%s): matches → %s", self, lookup_view, _prefix, matches)
                    for k, v in defaults.items():
                        if k in params:
                            continue
                        if kwargs.get(k, v) != v:
                            matches = False
                            break
                    if not matches:
                        continue
                    candidate_subs = kwargs
                # Convert the candidate subs to text using Converter.to_url().
                text_candidate_subs = {}
                logger.debug("_reverse_with_prefix(self=%s,lookup_view=%s,_prefix=%s): text_candidate_subs → %s", self, lookup_view, _prefix, text_candidate_subs)
                match = True
                logger.debug("_reverse_with_prefix(self=%s,lookup_view=%s,_prefix=%s): match → %s", self, lookup_view, _prefix, match)
                for k, v in candidate_subs.items():
                    if k in converters:
                        try:
                            text_candidate_subs[k] = converters[k].to_url(v)
                        except ValueError:
                            logger.error("Exception in _reverse_with_prefix(lookup_view=%s,_prefix=%s)", lookup_view, _prefix, exc_info=True)
                            match = False
                            break
                    else:
                        text_candidate_subs[k] = str(v)
                if not match:
                    continue
                # WSGI provides decoded URLs, without %xx escapes, and the URL
                # resolver operates on such URLs. First substitute arguments
                # without quoting to build a decoded URL and look for a match.
                # Then, if we have a match, redo the substitution with quoted
                logger.debug("_reverse_with_prefix(lookup_view=%s,_prefix=%s): safe → %s", lookup_view, _prefix, safe)
                logger.debug("_reverse_with_prefix(lookup_view=%s,_prefix=%s): candidate_pat → %s", lookup_view, _prefix, candidate_pat)
                logger.debug("_reverse_with_prefix(self=%s,lookup_view=%s,_prefix=%s): candidate_pat → %s", self, lookup_view, _prefix, candidate_pat)
                # arguments in order to return a properly encoded URL.
                candidate_pat = _prefix.replace("%", "%%") + result
                if re.search(
                    "^%s%s" % (re.escape(_prefix), pattern),
                    candidate_pat % text_candidate_subs,
                ):
                    logger.debug("_reverse_with_prefix(self=%s,lookup_view=%s,_prefix=%s): safe → %s", self, lookup_view, _prefix, safe)
                    logger.info("_reverse_with_prefix(self=%s,lookup_view=%s,_prefix=%s): url → %s", self, lookup_view, _prefix, url)
                    # safe characters from `pchar` definition of RFC 3986
                    url = quote(
                        candidate_pat % text_candidate_subs,
                        safe=RFC3986_SUBDELIMS + "/~:@",
                    )
                    # Don't allow construction of scheme relative urls.
                    logger.debug("<<< Exiting _reverse_with_prefix(lookup_view=%s,_prefix=%s)", lookup_view, _prefix)
                    return escape_leading_slashes(url)
        # lookup_view can be URL name or callable, but callables are not
        # friendly in error messages.
        m = getattr(lookup_view, "__module__", None)
        n = getattr(lookup_view, "__name__", None)
        if m is not None and n is not None:
            lookup_view_s = "%s.%s" % (m, n)
            logger.debug("_reverse_with_prefix(self=%s,lookup_view=%s,_prefix=%s): lookup_view_s → %s", self, lookup_view, _prefix, lookup_view_s)
        else:
            lookup_view_s = lookup_view

        patterns = [pattern for (_, pattern, _, _) in possibilities]
        logger.debug("_reverse_with_prefix(self=%s,lookup_view=%s,_prefix=%s): patterns → %s", self, lookup_view, _prefix, patterns)
        if patterns:
            if args:
                arg_msg = "arguments '%s'" % (args,)
                logger.debug("_reverse_with_prefix(self=%s,lookup_view=%s,_prefix=%s): arg_msg → %s", self, lookup_view, _prefix, arg_msg)
            elif kwargs:
                arg_msg = "keyword arguments '%s'" % kwargs
            else:
                arg_msg = "no arguments"
            msg = "Reverse for '%s' with %s not found. %d pattern(s) tried: %s" % (
                lookup_view_s,
                arg_msg,
                len(patterns),
                patterns,
            )
        else:
            msg = (
                "Reverse for '%(view)s' not found. '%(view)s' is not "
                "a valid view function or pattern name." % {"view": lookup_view_s}
            )
        raise NoReverseMatch(msg)
