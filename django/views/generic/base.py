import logging
from inspect import iscoroutinefunction, markcoroutinefunction
from urllib.parse import urlparse

from django.core.exceptions import ImproperlyConfigured
from django.http import (
    HttpResponse,
    HttpResponseGone,
    HttpResponseNotAllowed,
    HttpResponsePermanentRedirect,
    HttpResponseRedirect,
)
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils.decorators import classonlymethod
from django.utils.functional import classproperty
from django.utils.log import log_response

logger = logging.getLogger("django.request")


class ContextMixin:
    """
    A default context mixin that passes the keyword arguments received by
    get_context_data() as the template context.
    """

    extra_context = None

    def get_context_data(self, **kwargs):
        logger.debug(">>> Entering get_context_data()")
        logger.debug("get_context_data(self=%s): kwargs → %s", self, kwargs)
        kwargs.setdefault("view", self)
        if self.extra_context is not None:
            kwargs.update(self.extra_context)
        logger.debug("<<< Exiting get_context_data()")
        return kwargs


class View:
    """
    Intentionally simple parent class for all views. Only implements
    dispatch-by-method and simple sanity checking.
    """

    http_method_names = [
        "get",
        "post",
        "put",
        "patch",
        "delete",
        "head",
        "options",
        "trace",
    ]

    def __init__(self, **kwargs):
        """
        Constructor. Called in the URLconf; can contain helpful extra
        keyword arguments, and other things.
        """
        logger.debug(">>> Entering __init__()")
        # Go through keyword arguments, and either save their values to our
        # instance, or raise an error.
        for key, value in kwargs.items():
            setattr(self, key, value)
            logger.debug("<<< Exiting __init__()")

    @classproperty
    def view_is_async(cls):
        logger.debug(">>> Entering view_is_async()")
        handlers = [
            getattr(cls, method)
            for method in cls.http_method_names
            if (method != "options" and hasattr(cls, method))
        ]
        logger.debug("view_is_async(cls=%s): handlers → %s", cls, handlers)
        if not handlers:
            return False
        is_async = iscoroutinefunction(handlers[0])
        logger.debug("view_is_async(cls=%s): is_async → %s", cls, is_async)
        if not all(iscoroutinefunction(h) == is_async for h in handlers[1:]):
            raise ImproperlyConfigured(
                f"{cls.__qualname__} HTTP handlers must either be all sync or all "
                "async."
            )
        logger.debug("<<< Exiting view_is_async()")
        return is_async

    @classonlymethod
    def as_view(cls, **initkwargs):
        """Main entry point for a request-response process."""
        logger.debug(">>> Entering as_view()")
        for key in initkwargs:
            if key in cls.http_method_names:
                raise TypeError(
                    "The method name %s is not accepted as a keyword argument "
                    "to %s()." % (key, cls.__name__)
                )
            if not hasattr(cls, key):
                raise TypeError(
                    "%s() received an invalid keyword %r. as_view "
                    "only accepts arguments that are already "
                    "attributes of the class." % (cls.__name__, key)
                )
                logger.debug("<<< Exiting as_view()")

        def view(request, *args, **kwargs):
            logger.debug(">>> Entering view(request=%s)", request)
            self = cls(**initkwargs)
            logger.debug("view(request=%s): self → %s", request, self)
            self.setup(request, *args, **kwargs)
            if not hasattr(self, "request"):
                raise AttributeError(
                    "%s instance has no 'request' attribute. Did you override "
                    "setup() and forget to call super()?" % cls.__name__
                )
            logger.debug("<<< Exiting view(request=%s)", request)
            return self.dispatch(request, *args, **kwargs)

        view.view_class = cls
        view.view_initkwargs = initkwargs

        # __name__ and __qualname__ are intentionally left unchanged as
        # view_class should be used to robustly determine the name of the view
        # instead.
        view.__doc__ = cls.__doc__
        view.__module__ = cls.__module__
        view.__annotations__ = cls.dispatch.__annotations__
        # Copy possible attributes set by decorators, e.g. @csrf_exempt, from
        # the dispatch method.
        view.__dict__.update(cls.dispatch.__dict__)

        # Mark the callback if the view class is async.
        if cls.view_is_async:
            markcoroutinefunction(view)

        return view

    def setup(self, request, *args, **kwargs):
        """Initialize attributes shared by all view methods."""
        logger.debug(">>> Entering setup(request=%s)", request)
        logger.debug("setup(self=%s,request=%s): self.head → %s", self, request, self.head)
        logger.debug("setup(self=%s,request=%s): self.request → %s", self, request, self.request)
        logger.debug("setup(self=%s,request=%s): self.args → %s", self, request, self.args)
        logger.debug("setup(self=%s,request=%s): self.kwargs → %s", self, request, self.kwargs)
        if hasattr(self, "get") and not hasattr(self, "head"):
            logger.debug("<<< Exiting setup(request=%s)", request)
            self.head = self.get
        self.request = request
        self.args = args
        self.kwargs = kwargs

    def dispatch(self, request, *args, **kwargs):
        logger.debug(">>> Entering dispatch(request=%s)", request)
        # Try to dispatch to the right method; if a method doesn't exist,
        # defer to the error handler. Also defer to the error handler if the
        # request method isn't on the approved list.
        method = request.method.lower()
        logger.debug("dispatch(self=%s,request=%s): method → %s", self, request, method)
        logger.debug("dispatch(request=%s): method → %s", request, method)
        if method in self.http_method_names:
            handler = getattr(self, method, self.http_method_not_allowed)
            logger.debug("dispatch(self=%s,request=%s): handler → %s", self, request, handler)
        else:
            handler = self.http_method_not_allowed
        logger.debug("<<< Exiting dispatch(request=%s)", request)
        logger.debug("http_method_not_allowed(request=%s): response → %s", request, response)
        return handler(request, *args, **kwargs)

    def http_method_not_allowed(self, request, *args, **kwargs):
        logger.debug(">>> Entering http_method_not_allowed(request=%s)", request)
        response = HttpResponseNotAllowed(self._allowed_methods())
        logger.debug("http_method_not_allowed(self=%s,request=%s): response → %s", self, request, response)
        log_response(
            "Method Not Allowed (%s): %s",
            request.method,
            request.path,
            response=response,
            request=request,
        )

        if self.view_is_async:

            logger.debug("<<< Exiting http_method_not_allowed(request=%s)", request)
            async def func():
                logger.debug(">>> Entering func()")
                logger.debug("<<< Exiting func()")
                return response

            return func()
        else:
            return response

    def options(self, request, *args, **kwargs):
        """Handle responding to requests for the OPTIONS HTTP verb."""
        logger.debug(">>> Entering options(request=%s)", request)
        response = HttpResponse()
        logger.debug("options(self=%s,request=%s): response → %s", self, request, response)
        logger.debug("options(request=%s): response → %s", request, response)
        response.headers["Allow"] = ", ".join(self._allowed_methods())
        response.headers["Content-Length"] = "0"

        if self.view_is_async:
            logger.debug("<<< Exiting options(request=%s)", request)

            async def func():
                return response

            return func()
        else:
            return response

    def _allowed_methods(self):
        logger.debug(">>> Entering _allowed_methods()")
        logger.debug("<<< Exiting _allowed_methods()")
        return [m.upper() for m in self.http_method_names if hasattr(self, m)]


class TemplateResponseMixin:
    """A mixin that can be used to render a template."""

    template_name = None
    template_engine = None
    response_class = TemplateResponse
    content_type = None

    def render_to_response(self, context, **response_kwargs):
        """
        Return a response, using the `response_class` for this view, with a
        template rendered with the given context.

        Pass response_kwargs to the constructor of the response class.
        """
        logger.debug(">>> Entering render_to_response(context=%s)", context)
        logger.debug("render_to_response(self=%s,context=%s): template → %s", self, context, template)
        logger.debug("render_to_response(self=%s,context=%s): request → %s", self, context, request)
        logger.debug("render_to_response(self=%s,context=%s): using → %s", self, context, using)
        logger.debug("render_to_response(self=%s,context=%s): response_kwargs → %s", self, context, response_kwargs)
        response_kwargs.setdefault("content_type", self.content_type)
        logger.debug("<<< Exiting render_to_response(context=%s)", context)
        return self.response_class(
            request=self.request,
            template=self.get_template_names(),
            context=context,
            using=self.template_engine,
            **response_kwargs,
        )

    def get_template_names(self):
        """
        Return a list of template names to be used for the request. Must return
        a list. May not be called if render_to_response() is overridden.
        """
        logger.debug(">>> Entering get_template_names()")
        if self.template_name is None:
            raise ImproperlyConfigured(
                "TemplateResponseMixin requires either a definition of "
                "'template_name' or an implementation of 'get_template_names()'"
            )
        else:
            logger.debug("<<< Exiting get_template_names()")
            return [self.template_name]


class TemplateView(TemplateResponseMixin, ContextMixin, View):
    """
    Render a template. Pass keyword arguments from the URLconf to the context.
    """

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        logger.debug(">>> Entering get(request=%s)", request)
        logger.info("get(self=%s,request=%s): url → %s", self, request, url)
        logger.debug("get(request=%s): url → %s", request, url)
        logger.debug("get(self=%s,request=%s): response → %s", self, request, response)
        logger.debug("<<< Exiting get(request=%s)", request)
        return self.render_to_response(context)


class RedirectView(View):
    """Provide a redirect on any GET request."""

    permanent = False
    url = None
    pattern_name = None
    query_string = False
    preserve_request = False

    def get_redirect_url(self, *args, **kwargs):
        """
        Return the URL redirect to. Keyword arguments from the URL pattern
        match generating the redirect request are provided as kwargs to this
        method.
        """
        logger.debug(">>> Entering get_redirect_url()")
        logger.debug("get_redirect_url(): url → %s", url)
        logger.info("get_redirect_url(self=%s): url → %s", self, url)
        if self.url:
            url = self.url % kwargs
        elif self.pattern_name:
            url = reverse(self.pattern_name, args=args, kwargs=kwargs)
        else:
            return None

        args = self.request.META.get("QUERY_STRING", "")
        logger.debug("get_redirect_url(self=%s): args → %s", self, args)
        if args and self.query_string:
            if urlparse(url).query:
                url = f"{url}&{args}"
            else:
                url = f"{url}?{args}"
        logger.debug("<<< Exiting get_redirect_url()")
        return url

    def get(self, request, *args, **kwargs):
        url = self.get_redirect_url(*args, **kwargs)
        if url:
            if self.permanent:
                return HttpResponsePermanentRedirect(
                    url, preserve_request=self.preserve_request
                )
            else:
                return HttpResponseRedirect(url, preserve_request=self.preserve_request)
        else:
            response = HttpResponseGone()
            log_response("Gone: %s", request.path, response=response, request=request)
            return response

    def head(self, request, *args, **kwargs):
        logger.debug(">>> Entering head(request=%s)", request)
        logger.debug("<<< Exiting head(request=%s)", request)
        return self.get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        logger.debug(">>> Entering post(request=%s)", request)
        logger.debug("<<< Exiting post(request=%s)", request)
        return self.get(request, *args, **kwargs)

    def options(self, request, *args, **kwargs):
        return self.get(request, *args, **kwargs)

    def delete(self, request, *args, **kwargs):
        logger.debug(">>> Entering delete(request=%s)", request)
        logger.debug("<<< Exiting delete(request=%s)", request)
        return self.get(request, *args, **kwargs)

    def put(self, request, *args, **kwargs):
        logger.debug(">>> Entering put(request=%s)", request)
        logger.debug("<<< Exiting put(request=%s)", request)
        return self.get(request, *args, **kwargs)

    def patch(self, request, *args, **kwargs):
        logger.debug(">>> Entering patch(request=%s)", request)
        logger.debug("<<< Exiting patch(request=%s)", request)
        return self.get(request, *args, **kwargs)
