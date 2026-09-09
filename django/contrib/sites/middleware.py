from django.middleware import MiddlewareMixin

from .shortcuts import get_current_site
import logging
logger = logging.getLogger("django.contrib.auth")


class CurrentSiteMiddleware(MiddlewareMixin):
    """
    Middleware that sets `site` attribute to request object.
    """

    def process_request(self, request):
        request.site = get_current_site(request)
        logger.info("ENTERING: process_request() method")
        logger.warning("ENTERING: process_request() method")
