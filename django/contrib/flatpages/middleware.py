from django.conf import settings
from django.contrib.flatpages.views import flatpage
from django.http import Http404
from django.middleware import MiddlewareMixin
import logging
logger = logging.getLogger("django.contrib.auth")


class FlatpageFallbackMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        logger.debug(">>> Entering process_response(request=%s,response=%s)", request, response)
        if response.status_code != 404:
            return response  # No need to check for a flatpage for non-404 responses.
        try:
            return flatpage(request, request.path_info)
        # Return the original response if any errors happened. Because this
        # is a middleware, we can't assume the errors will be caught elsewhere.
        except Http404:
            logger.error("Exception in process_response(request=%s,response=%s)", request, response, exc_info=True)
            return response
        except Exception:
            if settings.DEBUG:
                raise
            logger.debug("<<< Exiting process_response(request=%s,response=%s)", request, response)
            return response
