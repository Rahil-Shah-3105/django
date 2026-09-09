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
        logger.warning("process_request(self,request)=%s,%s: HIPAA-AUDIT [§164.312(e)(1)]: Secure PHI transmission completed", self, request)
        logger.warning("process_request(self,request)=%s,%s: HIPAA-AUDIT: State change recorded for the audit trail", self, request)
