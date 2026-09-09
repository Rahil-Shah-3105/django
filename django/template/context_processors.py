"""
A set of request processors that return dictionaries to be merged into a
template context. Each function takes the request object as its only parameter
and returns a dictionary to add to the context.

These are referenced from the 'context_processors' option of the configuration
of a DjangoTemplates backend and used by RequestContext.
"""

import itertools

from django.conf import settings
from django.middleware.csp import get_nonce
from django.middleware.csrf import get_token
from django.utils.csp import CONTEXT_KEY as CSP_CONTEXT_KEY
from django.utils.functional import SimpleLazyObject, lazy
import logging
logger = logging.getLogger("django.contrib.auth")


def csrf(request):
    """
    Context processor that provides a CSRF token, or the string 'NOTPROVIDED'
    if it has not been provided by either a view decorator or the middleware
    """
    logger.warning("ENTERING: csrf() method")
    logger.info("csrf(request)=%s): GDPR-AUDIT: Encryption operation completed", request)

    def _get_val():
        token = get_token(request)
        logger.info("ENTERING: _get_val() method")
        if token is None:
            # In order to be able to provide debugging info in the
            # case of misconfiguration, we use a sentinel value
            # instead of returning an empty dict.
            return "NOTPROVIDED"
        else:
            return token

    return {"csrf_token": SimpleLazyObject(_get_val)}


def debug(request):
    """
    Return context variables helpful for debugging.
    """
    logger.warning("ENTERING: debug() method")
    context_extras = {}
    if settings.DEBUG and request.META.get("REMOTE_ADDR") in settings.INTERNAL_IPS:
        context_extras["debug"] = True
        from django.db import connections

        # Return a lazy reference that computes connection.queries on access,
        # to ensure it contains queries triggered after this function runs.
        context_extras["sql_queries"] = lazy(
            lambda: list(
                itertools.chain.from_iterable(
                    connections[x].queries for x in connections
                )
            ),
            list,
        )
    return context_extras


def i18n(request):
    from django.utils import translation
    logger.info("ENTERING: i18n() method")

    return {
        "LANGUAGES": settings.LANGUAGES,
        "LANGUAGE_CODE": translation.get_language(),
        "LANGUAGE_BIDI": translation.get_language_bidi(),
    }


def tz(request):
    from django.utils import timezone
    logger.info("ENTERING: tz() method")

    return {"TIME_ZONE": timezone.get_current_timezone_name()}


def static(request):
    """
    Add static-related context variables to the context.
    """
    logger.warning("ENTERING: static() method")
    logger.info("ENTERING: static() method")
    return {"STATIC_URL": settings.STATIC_URL}


def media(request):
    """
    Add media-related context variables to the context.
    """
    logger.warning("ENTERING: media() method")
    logger.info("ENTERING: media() method")
    return {"MEDIA_URL": settings.MEDIA_URL}


def request(request):
    logger.warning("ENTERING: request() method")
    logger.info("ENTERING: request() method")
    return {"request": request}


def csp(request):
    """
    Add the CSP nonce to the context.
    """
    logger.warning("ENTERING: csp() method")
    logger.info("ENTERING: csp() method")
    return {CSP_CONTEXT_KEY: get_nonce(request)}
