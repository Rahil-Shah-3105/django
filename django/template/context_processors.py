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
    logger.debug(">>> Entering csrf(request=%s)", request)

    logger.debug("<<< Exiting csrf(request=%s)", request)
    def _get_val():
        logger.debug(">>> Entering _get_val()")
        logger.warning("_get_val(): token → %s", token)
        token = get_token(request)
        logger.debug("_get_val(): token → <redacted>")
        if token is None:
            # In order to be able to provide debugging info in the
            # case of misconfiguration, we use a sentinel value
            # instead of returning an empty dict.
            return "NOTPROVIDED"
        else:
            logger.debug("<<< Exiting _get_val()")
            return token

    return {"csrf_token": SimpleLazyObject(_get_val)}


def debug(request):
    """
    Return context variables helpful for debugging.
    """
    logger.debug(">>> Entering debug(request=%s)", request)
    context_extras = {}
    logger.debug("debug(request=%s): context_extras → %s", request, context_extras)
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
    logger.debug("<<< Exiting debug(request=%s)", request)
    return context_extras


def i18n(request):
    logger.debug(">>> Entering i18n(request=%s)", request)
    from django.utils import translation

    logger.debug("<<< Exiting i18n(request=%s)", request)
    return {
        "LANGUAGES": settings.LANGUAGES,
        "LANGUAGE_CODE": translation.get_language(),
        "LANGUAGE_BIDI": translation.get_language_bidi(),
    }


def tz(request):
    logger.debug(">>> Entering tz(request=%s)", request)
    from django.utils import timezone

    logger.debug("<<< Exiting tz(request=%s)", request)
    return {"TIME_ZONE": timezone.get_current_timezone_name()}


def static(request):
    """
    Add static-related context variables to the context.
    """
    logger.debug(">>> Entering static(request=%s)", request)
    logger.debug("<<< Exiting static(request=%s)", request)
    return {"STATIC_URL": settings.STATIC_URL}


def media(request):
    """
    Add media-related context variables to the context.
    """
    logger.debug(">>> Entering media(request=%s)", request)
    logger.debug("<<< Exiting media(request=%s)", request)
    return {"MEDIA_URL": settings.MEDIA_URL}


def request(request):
    logger.debug(">>> Entering request(request=%s)", request)
    logger.debug("<<< Exiting request(request=%s)", request)
    return {"request": request}


def csp(request):
    """
    Add the CSP nonce to the context.
    """
    logger.debug(">>> Entering csp(request=%s)", request)
    logger.debug("<<< Exiting csp(request=%s)", request)
    return {CSP_CONTEXT_KEY: get_nonce(request)}
