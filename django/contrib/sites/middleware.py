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
        logger.warning("process_request(self,request)=%s,%s: EUAIACT-AUDIT: State change recorded for the audit trail", self, request)
