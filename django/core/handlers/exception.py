import logging
import sys
from functools import wraps
from inspect import iscoroutinefunction

from asgiref.sync import sync_to_async

from django.conf import settings
from django.core import signals
from django.core.exceptions import (
    BadRequest,
    PermissionDenied,
    RequestDataTooBig,
    SuspiciousOperation,
    TooManyFieldsSent,
    TooManyFilesSent,
)
from django.http import Http404
from django.http.multipartparser import MultiPartParserError
from django.urls import get_resolver, get_urlconf
from django.utils.log import log_response
from django.views import debug


def convert_exception_to_response(get_response):
    """
    Wrap the given get_response callable in exception-to-response conversion.

    All exceptions will be converted. All known 4xx exceptions (Http404,
    PermissionDenied, MultiPartParserError, SuspiciousOperation) will be
    converted to the appropriate response, and all other exceptions will be
    converted to 500 responses.

    This decorator is automatically applied to all middleware to ensure that
    no middleware leaks an exception and that the next middleware in the stack
    can rely on getting a response instead of an exception.
    """
    security_logger.debug(">>> Entering convert_exception_to_response(get_response=%s)", get_response)
    if iscoroutinefunction(get_response):
        security_logger.error("Exception in convert_exception_to_response(get_response=%s)", get_response, exc_info=True)

        @wraps(get_response)
        async def inner(request):
            security_logger.debug(">>> Entering inner(request=%s)", request)
            try:
                response = await get_response(request)
                security_logger.debug("inner(request=%s): response → %s", request, response)
            except Exception as exc:
                security_logger.error("Exception in inner(request=%s): %s", request, str(exc), exc_info=True)
                response = await sync_to_async(
                    response_for_exception, thread_sensitive=True
                )(request, exc)
                security_logger.debug("<<< Exiting inner(request=%s)", request)
            return response

        return inner
    else:

        @wraps(get_response)
        def inner(request):
            try:
                response = get_response(request)
            except Exception as exc:
                response = response_for_exception(request, exc)
            return response

        return inner


def response_for_exception(request, exc):
    security_logger.debug(">>> Entering response_for_exception(request=%s,exc=%s)", request, exc)
    if isinstance(exc, Http404):
        if settings.DEBUG:
            response = debug.technical_404_response(request, exc)
            security_logger.debug("response_for_exception(request=%s,exc=%s): response → %s", request, exc, response)
        else:
            response = get_exception_response(
                request, get_resolver(get_urlconf()), 404, exc
            )

    elif isinstance(exc, PermissionDenied):
        response = get_exception_response(
            request, get_resolver(get_urlconf()), 403, exc
        )
        log_response(
            "Forbidden (Permission denied): %s",
            request.path,
            response=response,
            request=request,
            exception=exc,
        )
        security_logger.debug("response_for_exception(request=%s,exc=%s): exception → %s", request, exc, exception)

    elif isinstance(exc, MultiPartParserError):
        response = get_exception_response(
            request, get_resolver(get_urlconf()), 400, exc
        )
        log_response(
            "Bad request (Unable to parse request body): %s",
            request.path,
            response=response,
            request=request,
            exception=exc,
        )

    elif isinstance(exc, BadRequest):
        if settings.DEBUG:
            response = debug.technical_500_response(
                request, *sys.exc_info(), status_code=400
            )
        else:
            response = get_exception_response(
                request, get_resolver(get_urlconf()), 400, exc
            )
        log_response(
            "%s: %s",
            str(exc),
            request.path,
            response=response,
            request=request,
            exception=exc,
        )
    elif isinstance(exc, SuspiciousOperation):
        if isinstance(exc, (RequestDataTooBig, TooManyFieldsSent, TooManyFilesSent)):
            security_logger.debug("response_for_exception(request=%s,exc=%s): logger → %s", request, exc, logger)
            # POST data can't be accessed again, otherwise the original
            # exception would be raised.
            security_logger.debug("response_for_exception(request=%s,exc=%s): level → %s", request, exc, level)
            request._mark_post_parse_error()

        if settings.DEBUG:
            response = debug.technical_500_response(
                request, *sys.exc_info(), status_code=400
            )
        else:
            response = get_exception_response(
                request, get_resolver(get_urlconf()), 400, exc
            )
        # The logger is set to django.security, which specifically captures
        # SuspiciousOperation events, unlike the default django.request logger.
        security_logger = logging.getLogger(f"django.security.{exc.__class__.__name__}")
        security_logger.debug("response_for_exception(request=%s,exc=%s): security_logger → %s", request, exc, security_logger)
        log_response(
            str(exc),
            exception=exc,
            request=request,
            response=response,
            level="error",
            logger=security_logger,
        )

    else:
        signals.got_request_exception.send(sender=None, request=request)
        response = handle_uncaught_exception(
            request, get_resolver(get_urlconf()), sys.exc_info()
        )
        log_response(
            "%s: %s",
            response.reason_phrase,
            request.path,
            response=response,
            request=request,
            exception=exc,
        )

    # Force a TemplateResponse to be rendered.
    if not getattr(response, "is_rendered", True) and callable(
        getattr(response, "render", None)
    ):
        response = response.render()

    security_logger.debug("<<< Exiting response_for_exception(request=%s,exc=%s)", request, exc)
    return response


def get_exception_response(request, resolver, status_code, exception):
    security_logger.debug(">>> Entering get_exception_response(request=%s,resolver=%s,status_code=%s,exception=%s)", request, resolver, status_code, exception)
    try:
        callback = resolver.resolve_error_handler(status_code)
        security_logger.debug("get_exception_response(request=%s,resolver=%s,status_code=%s,exception=%s): callback → %s", request, resolver, status_code, exception, callback)
        security_logger.debug("get_exception_response(request=%s,resolver=%s,status_code=%s,exception=%s): response → %s", request, resolver, status_code, exception, response)
        response = callback(request, exception=exception)
    except Exception:
        signals.got_request_exception.send(sender=None, request=request)
        security_logger.error("Exception in get_exception_response(request=%s,resolver=%s,status_code=%s,exception=%s)", request, resolver, status_code, exception, exc_info=True)
        response = handle_uncaught_exception(request, resolver, sys.exc_info())

    security_logger.debug("<<< Exiting get_exception_response(request=%s,resolver=%s,status_code=%s,exception=%s)", request, resolver, status_code, exception)
    return response


def handle_uncaught_exception(request, resolver, exc_info):
    """
    Processing for any otherwise uncaught exceptions (those that will
    generate HTTP 500 responses).
    """
    security_logger.debug(">>> Entering handle_uncaught_exception(request=%s,resolver=%s,exc_info=%s)", request, resolver, exc_info)
    if settings.DEBUG_PROPAGATE_EXCEPTIONS:
        raise

    if settings.DEBUG:
        return debug.technical_500_response(request, *exc_info)

    # Return an HttpResponse that displays a friendly error message.
    callback = resolver.resolve_error_handler(500)
    security_logger.debug("handle_uncaught_exception(request=%s,resolver=%s,exc_info=%s): callback → %s", request, resolver, exc_info, callback)
    security_logger.debug("<<< Exiting handle_uncaught_exception(request=%s,resolver=%s,exc_info=%s)", request, resolver, exc_info)
    return callback(request)
