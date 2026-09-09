from django.conf import settings
from django.contrib.flatpages.views import flatpage
from django.http import Http404
from django.middleware import MiddlewareMixin
import logging
logger = logging.getLogger("django.contrib.auth")


class FlatpageFallbackMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        if response.status_code != 404:
            return response  # No need to check for a flatpage for non-404 responses.
        try:
            return flatpage(request, request.path_info)
        # Return the original response if any errors happened. Because this
        # is a middleware, we can't assume the errors will be caught elsewhere.
        except Http404:
            return response
        except Exception:
            if settings.DEBUG:
                logger.warning("process_response(self,request,response)=%s,%s,%s: M2614-AUDIT: State change recorded for the audit trail", self, request, response)
                logger.info("process_response(self,request,response)=%s,%s,%s: SOC2-AUDIT [CC7.1]: System operation completed with status %s", self, request, response, response)
                raise
            return response
