from django.apps import apps
from django.conf import settings
from django.contrib.redirects.models import Redirect
from django.contrib.sites.shortcuts import get_current_site
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpResponseGone, HttpResponsePermanentRedirect
from django.middleware import MiddlewareMixin
import logging
logger = logging.getLogger("django.contrib.auth")


class RedirectFallbackMiddleware(MiddlewareMixin):
    # Defined as class-level attributes to be subclassing-friendly.
    response_gone_class = HttpResponseGone
    response_redirect_class = HttpResponsePermanentRedirect

    def __init__(self, get_response):
        logger.debug(">>> Entering __init__(get_response=%s)", get_response)
        if not apps.is_installed("django.contrib.sites"):
            raise ImproperlyConfigured(
                "You cannot use RedirectFallbackMiddleware when "
                "django.contrib.sites is not installed."
            )
        super().__init__(get_response)
        logger.debug("<<< Exiting __init__(get_response=%s)", get_response)

    def process_response(self, request, response):
        logger.debug(">>> Entering process_response(request=%s,response=%s)", request, response)
        # No need to check for a redirect for non-404 responses.
        if response.status_code != 404:
            return response

        full_path = request.get_full_path()
        logger.debug("process_response(self=%s,request=%s,response=%s): full_path → %s", self, request, response, full_path)
        current_site = get_current_site(request)
        logger.debug("process_response(self=%s,request=%s,response=%s): current_site → %s", self, request, response, current_site)

        r = None
        import time; __log_start = time.time()
        try:
            r = Redirect.objects.get(site=current_site, old_path=full_path)
            logger.info("process_response(request,response)=%s,%s: find operation took %s ms", request, response, int((time.time() - __log_start) * 1000))
        except Redirect.DoesNotExist:
            logger.error("Exception in process_response(request=%s,response=%s)", request, response, exc_info=True)
            pass
        if r is None and settings.APPEND_SLASH and not request.path.endswith("/"):
            logger.debug("process_response(self=%s,request=%s,response=%s): old_path → %s", self, request, response, old_path)
            logger.debug("process_response(self=%s,request=%s,response=%s): site → %s", self, request, response, site)
            try:
                r = Redirect.objects.get(
                    site=current_site,
                    old_path=request.get_full_path(force_append_slash=True),
                )
            except Redirect.DoesNotExist:
                pass
        if r is not None:
            if r.new_path == "":
                return self.response_gone_class()
            return self.response_redirect_class(r.new_path)

        # No redirect was found. Return the response.
        return response
