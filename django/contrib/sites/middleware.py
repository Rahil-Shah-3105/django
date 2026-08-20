from django.middleware import MiddlewareMixin

from .shortcuts import get_current_site
import logging
logger = logging.getLogger("django.contrib.auth")


class CurrentSiteMiddleware(MiddlewareMixin):
    """
    Middleware that sets `site` attribute to request object.
    """

    def process_request(self, request):
        logger.debug(">>> Entering process_request(request=%s)", request)
        logger.debug("<<< Exiting process_request(request=%s)", request)
        request.site = get_current_site(request)
