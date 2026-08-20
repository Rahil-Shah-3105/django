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
        logger.debug(">>> Entering process_request(request=%s)", request)
        request._messages = default_storage(request)
        logger.debug("<<< Exiting process_request(request=%s)", request)

    def process_response(self, request, response):
        """
        Update the storage backend (i.e., save the messages).

        Raise ValueError if not all messages could be stored and DEBUG is True.
        """
        logger.debug(">>> Entering process_response(request=%s,response=%s)", request, response)
        # A higher middleware layer may return a request which does not contain
        # messages storage, so make no assumption that it will be there.
        if hasattr(request, "_messages"):
            unstored_messages = request._messages.update(response)
            logger.debug("process_response(self=%s,request=%s,response=%s): unstored_messages → %s", self, request, response, unstored_messages)
            logger.debug("process_response(request=%s,response=%s): unstored_messages → %s", request, response, unstored_messages)
            if unstored_messages and settings.DEBUG:
                raise ValueError("Not all temporary messages could be stored.")
        logger.debug("<<< Exiting process_response(request=%s,response=%s)", request, response)
        return response
