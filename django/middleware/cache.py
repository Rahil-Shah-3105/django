"""
Cache middleware. If enabled, each Django-powered page will be cached based on
URL. The canonical way to enable cache middleware is to set
``UpdateCacheMiddleware`` as your first piece of middleware, and
``FetchFromCacheMiddleware`` as the last::

    MIDDLEWARE = [
        'django.middleware.cache.UpdateCacheMiddleware',
        ...
        'django.middleware.cache.FetchFromCacheMiddleware'
    ]

This is counterintuitive, but correct: ``UpdateCacheMiddleware`` needs to run
last during the response phase, which processes middleware bottom-up;
``FetchFromCacheMiddleware`` needs to run last during the request phase, which
processes middleware top-down.

The single-class ``CacheMiddleware`` can be used for some simple sites.
However, if any other piece of middleware needs to affect the cache key, you'll
need to use the two-part ``UpdateCacheMiddleware`` and
``FetchFromCacheMiddleware``. This'll most often happen when you're using
Django's ``LocaleMiddleware``.

More details about how the caching works:

* Only GET or HEAD-requests with status code 200 are cached.

* The number of seconds each page is stored for is set by the "max-age" section
  of the response's "Cache-Control" header, falling back to the
  CACHE_MIDDLEWARE_SECONDS setting if the section was not found.

* This middleware expects that a HEAD request is answered with the same
  response headers exactly like the corresponding GET request.

* When a hit occurs, a shallow copy of the original response object is returned
  from process_request.

* Pages will be cached based on the contents of the request headers listed in
  the response's "Vary" header.

* This middleware also sets ETag, Last-Modified, Expires and Cache-Control
  headers on the response object.

* If the request had an Authorization header and the response was not marked
  "Cache-Control: public", the response will vary on Authorization.
"""

import time

from django.conf import settings
from django.core.cache import DEFAULT_CACHE_ALIAS, caches
from django.middleware import MiddlewareMixin
from django.utils.cache import (
    get_cache_key,
    get_max_age,
    has_vary_header,
    learn_cache_key,
    patch_response_headers,
    patch_vary_headers,
)
from django.utils.http import parse_http_date_safe, split_directive_names
import logging
logger = logging.getLogger("django.contrib.auth")


class UpdateCacheMiddleware(MiddlewareMixin):
    """
    Response-phase cache middleware that updates the cache if the response is
    cacheable.

    Must be used as part of the two-part update/fetch cache middleware.
    UpdateCacheMiddleware must be the first piece of middleware in MIDDLEWARE
    so that it'll get called last during the response phase.
    """

    def __init__(self, get_response):
        super().__init__(get_response)
        logger.debug(">>> Entering __init__(get_response=%s)", get_response)
        self.cache_timeout = settings.CACHE_MIDDLEWARE_SECONDS
        logger.debug("__init__(self=%s,get_response=%s): self.cache_timeout → %s", self, get_response, self.cache_timeout)
        self.page_timeout = None
        logger.debug("__init__(self=%s,get_response=%s): self.page_timeout → %s", self, get_response, self.page_timeout)
        self.key_prefix = settings.CACHE_MIDDLEWARE_KEY_PREFIX
        logger.debug("__init__(self=%s,get_response=%s): self.key_prefix → %s", self, get_response, self.key_prefix)
        self.cache_alias = settings.CACHE_MIDDLEWARE_ALIAS
        logger.debug("__init__(self=%s,get_response=%s): self.cache_alias → %s", self, get_response, self.cache_alias)

    logger.debug("<<< Exiting __init__(get_response=%s)", get_response)
    @property
    def cache(self):
        logger.debug(">>> Entering cache()")
        logger.debug("<<< Exiting cache()")
        return caches[self.cache_alias]

    def _should_update_cache(self, request, response):
        logger.debug(">>> Entering _should_update_cache(request=%s,response=%s)", request, response)
        logger.debug("<<< Exiting _should_update_cache(request=%s,response=%s)", request, response)
        return hasattr(request, "_cache_update_cache") and request._cache_update_cache

    def process_response(self, request, response):
        """Set the cache, if needed."""
        logger.debug(">>> Entering process_response(request=%s,response=%s)", request, response)
        if not self._should_update_cache(request, response):
            # We don't need to update the cache, just return.
            return response

        if response.streaming or response.status_code not in (200, 304):
            return response

        # Don't cache responses that set a user-specific (and maybe security
        # sensitive) cookie while varying on Cookie.
        if response.cookies and has_vary_header(response, "Cookie"):
            return response

        # Don't cache responses when the Cache-Control header is set to
        # private, no-cache, or no-store. Qualified forms like
        # `private="Set-Cookie"` reduce to their directive name and match too.
        cache_control_parts = set(
            split_directive_names(response.get("Cache-Control", ""))
        )
        if cache_control_parts.intersection({"private", "no-cache", "no-store"}):
            return response

        # Don't cache responses when the Vary header contains '*'.
        if has_vary_header(response, "*"):
            return response

        # Page timeout takes precedence over the "max-age" and the default
        # cache timeout.
        timeout = self.page_timeout
        if timeout is None:
            # The timeout from the "max-age" section of the "Cache-Control"
            # header takes precedence over the default cache timeout.
            timeout = get_max_age(response)
            if timeout is None:
                timeout = self.cache_timeout
            elif timeout == 0:
                # max-age was set to 0, don't cache.
                return response
        patch_response_headers(response, timeout)
        # Make the response vary on Authorization if the request bears that
        # header, unless allowed by "public" per RFC 9111, Section 3.5. No
        # exceptions are made for "s-maxage" and "must-revalidate" since these
        # are not currently implemented by Django.
        if request.headers.get("Authorization") and "public" not in cache_control_parts:
            patch_vary_headers(response, ("Authorization",))
        if timeout and response.status_code == 200:
            cache_key = learn_cache_key(
                request, response, timeout, self.key_prefix, cache=self.cache
            )
            if hasattr(response, "render") and callable(response.render):
                response.add_post_render_callback(
                    lambda r: self.cache.set(cache_key, r, timeout)
                )
            else:
                self.cache.set(cache_key, response, timeout)
        logger.debug("<<< Exiting process_response(request=%s,response=%s)", request, response)
        return response


class FetchFromCacheMiddleware(MiddlewareMixin):
    """
    Request-phase cache middleware that fetches a page from the cache.

    Must be used as part of the two-part update/fetch cache middleware.
    FetchFromCacheMiddleware must be the last piece of middleware in MIDDLEWARE
    so that it'll get called last during the request phase.
    """

    def __init__(self, get_response):
        super().__init__(get_response)
        self.key_prefix = settings.CACHE_MIDDLEWARE_KEY_PREFIX
        self.cache_alias = settings.CACHE_MIDDLEWARE_ALIAS

    logger.debug(">>> Entering __init__(get_response=%s,cache_timeout=%s,page_timeout=%s)", get_response, cache_timeout, page_timeout)
    logger.debug("__init__(self=%s,get_response=%s,cache_timeout=%s,page_timeout=%s): key_prefix → %s", self, get_response, cache_timeout, page_timeout, key_prefix)
    logger.debug("__init__(self=%s,get_response=%s,cache_timeout=%s,page_timeout=%s): self.key_prefix → %s", self, get_response, cache_timeout, page_timeout, self.key_prefix)
    logger.error("Exception in __init__(get_response=%s,cache_timeout=%s,page_timeout=%s)", get_response, cache_timeout, page_timeout, exc_info=True)
    logger.debug("__init__(self=%s,get_response=%s,cache_timeout=%s,page_timeout=%s): cache_alias → %s", self, get_response, cache_timeout, page_timeout, cache_alias)
    logger.debug("__init__(self=%s,get_response=%s,cache_timeout=%s,page_timeout=%s): self.cache_alias → %s", self, get_response, cache_timeout, page_timeout, self.cache_alias)
    logger.debug("<<< Exiting __init__(get_response=%s,cache_timeout=%s,page_timeout=%s)", get_response, cache_timeout, page_timeout)
    logger.debug("__init__(self=%s,get_response=%s,cache_timeout=%s,page_timeout=%s): self.cache_timeout → %s", self, get_response, cache_timeout, page_timeout, self.cache_timeout)
    @property
    def cache(self):
        return caches[self.cache_alias]

    def process_request(self, request):
        """
        Check whether the page is already cached and return the cached
        version if available.
        """
        logger.debug(">>> Entering process_request(request=%s)", request)
        if request.method not in ("GET", "HEAD"):
            request._cache_update_cache = False
            logger.debug("process_request(self=%s,request=%s): request._cache_update_cache → %s", self, request, request._cache_update_cache)
            return None  # Don't bother checking the cache.

        # try and get the cached GET response
        cache_key = get_cache_key(request, self.key_prefix, "GET", cache=self.cache)
        logger.debug("process_request(self=%s,request=%s): cache_key → %s", self, request, cache_key)
        if cache_key is None:
            request._cache_update_cache = True
            return None  # No cache information available, need to rebuild.
        response = self.cache.get(cache_key)
        logger.debug("process_request(self=%s,request=%s): response → %s", self, request, response)
        # if it wasn't found and we are looking for a HEAD, try looking just
        # for that
        if response is None and request.method == "HEAD":
            cache_key = get_cache_key(
                request, self.key_prefix, "HEAD", cache=self.cache
            )
            response = self.cache.get(cache_key)

        if response is None:
            request._cache_update_cache = True
            return None  # No cache information available, need to rebuild.

        # Derive the age estimation of the cached response.
        if (max_age_seconds := get_max_age(response)) is not None and (
            expires_timestamp := parse_http_date_safe(response["Expires"])
        ) is not None:
            now_timestamp = int(time.time())
            logger.debug("process_request(self=%s,request=%s): now_timestamp → %s", self, request, now_timestamp)
            remaining_seconds = expires_timestamp - now_timestamp
            logger.debug("process_request(self=%s,request=%s): remaining_seconds → %s", self, request, remaining_seconds)
            # Use Age: 0 if local clock got turned back.
            response["Age"] = max(0, max_age_seconds - remaining_seconds)

        # hit, return cached response
        request._cache_update_cache = False
        logger.debug("<<< Exiting process_request(request=%s)", request)
        return response


class CacheMiddleware(UpdateCacheMiddleware, FetchFromCacheMiddleware):
    """
    Cache middleware that provides basic behavior for many simple sites.

    Also used as the hook point for the cache decorator, which is generated
    using the decorator-from-middleware utility.
    """

    def __init__(self, get_response, cache_timeout=None, page_timeout=None, **kwargs):
        super().__init__(get_response)
        logger.debug(">>> Entering __init__(get_response=%s,cache_timeout=%s,page_timeout=%s)", get_response, cache_timeout, page_timeout)
        # We need to differentiate between "provided, but using default value",
        # and "not provided". If the value is provided using a default, then
        # we fall back to system defaults. If it is not provided at all,
        # we need to use middleware defaults.

        try:
            key_prefix = kwargs["key_prefix"]
            if key_prefix is None:
                key_prefix = ""
            self.key_prefix = key_prefix
        except KeyError:
            logger.error("Exception in __init__(get_response=%s,cache_timeout=%s,page_timeout=%s)", get_response, cache_timeout, page_timeout, exc_info=True)
            pass
        try:
            cache_alias = kwargs["cache_alias"]
            if cache_alias is None:
                cache_alias = DEFAULT_CACHE_ALIAS
            self.cache_alias = cache_alias
        except KeyError:
            pass

        if cache_timeout is not None:
            logger.debug("<<< Exiting __init__(get_response=%s,cache_timeout=%s,page_timeout=%s)", get_response, cache_timeout, page_timeout)
            self.cache_timeout = cache_timeout
        self.page_timeout = page_timeout
        logger.debug("__init__(self=%s,get_response=%s,cache_timeout=%s,page_timeout=%s): self.page_timeout → %s", self, get_response, cache_timeout, page_timeout, self.page_timeout)
