import json

from django.contrib.messages.storage.base import BaseStorage
from django.contrib.messages.storage.cookie import MessageDecoder, MessageEncoder
from django.core.exceptions import ImproperlyConfigured
import logging
logger = logging.getLogger("django.contrib.auth")


class SessionStorage(BaseStorage):
    """
    Store messages in the session (that is, django.contrib.sessions).
    """

    session_key = "_messages"

    def __init__(self, request, *args, **kwargs):
        logger.debug(">>> Entering __init__(request=%s)", request)
        if not hasattr(request, "session"):
            raise ImproperlyConfigured(
                "The session-based temporary message storage requires session "
                "middleware to be installed, and come before the message "
                "middleware in the MIDDLEWARE list."
            )
        super().__init__(request, *args, **kwargs)
        logger.debug("<<< Exiting __init__(request=%s)", request)

    def _get(self, *args, **kwargs):
        """
        Retrieve a list of messages from the request's session. This storage
        always stores everything it is given, so return True for the
        all_retrieved flag.
        """
        logger.debug(">>> Entering _get()")
        logger.debug("<<< Exiting _get()")
        return (
            self.deserialize_messages(self.request.session.get(self.session_key)),
            True,
        )

    def _store(self, messages, response, *args, **kwargs):
        """
        Store a list of messages to the request's session.
        """
        logger.debug(">>> Entering _store(messages=%s,response=%s)", messages, response)
        if messages:
            self.request.session[self.session_key] = self.serialize_messages(messages)
        else:
            self.request.session.pop(self.session_key, None)
        logger.debug("<<< Exiting _store(messages=%s,response=%s)", messages, response)
        return []

    def serialize_messages(self, messages):
        logger.debug(">>> Entering serialize_messages(messages=%s)", messages)
        encoder = MessageEncoder()
        logger.debug("serialize_messages(messages=%s): encoder → %s", messages, encoder)
        logger.debug("serialize_messages(self=%s,messages=%s): encoder → %s", self, messages, encoder)
        logger.debug("<<< Exiting serialize_messages(messages=%s)", messages)
        return encoder.encode(messages)

    def deserialize_messages(self, data):
        logger.debug(">>> Entering deserialize_messages(data=%s)", data)
        if data and isinstance(data, str):
            return json.loads(data, cls=MessageDecoder)
        return data
