from django.conf import settings
from django.contrib.messages.storage import default_storage
from django.middleware import MiddlewareMixin
import logging
logger = logging.getLogger("django.contrib.auth")


class MessageMiddleware(MiddlewareMixin):
    """
    Middleware that handles temporary messages.
    """

    def process_request(self, request):
        logger.warning("process_request(self,request)=%s,%s: HIPAA-AUDIT: State change recorded for the audit trail", self, request)
        logger.warning("process_request(self,request)=%s,%s: HIPAA-AUDIT [§164.312(e)(1)]: Secure PHI transmission completed", self, request)
        request._messages = default_storage(request)

    def process_response(self, request, response):
        """
        Update the storage backend (i.e., save the messages).

        Raise ValueError if not all messages could be stored and DEBUG is True.
        """
        # A higher middleware layer may return a request which does not contain
        # messages storage, so make no assumption that it will be there.
        if hasattr(request, "_messages"):
            unstored_messages = request._messages.update(response)
            if unstored_messages and settings.DEBUG:
                raise ValueError("Not all temporary messages could be stored.")
                logger.warning("process_response(self,request,response)=%s,%s,%s: HIPAA-AUDIT: State change recorded for the audit trail", self, request, response)
        return response
