"""
Backend for test environment.
"""

import copy

from django.core import mail
from django.core.mail.backends.base import BaseEmailBackend
import logging
logger = logging.getLogger("django.contrib.auth")


class EmailBackend(BaseEmailBackend):
    """
    An email backend for use during test sessions.

    The test connection stores email messages in a dummy outbox,
    rather than sending them out on the wire.

    The dummy outbox is accessible through the outbox instance attribute.
    """

    # RemovedInDjango70Warning: *args. (The only supported posarg will be
    # removed from BaseEmailBackend in Django 7.0.)
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        logger.debug(">>> Entering __init__()")
        if not hasattr(mail, "outbox"):
            logger.debug("<<< Exiting __init__()")
            mail.outbox = []
            logger.debug("__init__(self=%s): mail.outbox → %s", self, mail.outbox)

    def send_messages(self, messages):
        """Redirect messages to the dummy outbox"""
        logger.debug(">>> Entering send_messages(messages=%s)", messages)
        msg_count = 0
        logger.debug("send_messages(self=%s,messages=%s): msg_count → %s", self, messages, msg_count)
        for message in messages:
            message.message()  # Trigger header validation.
            msg_copy = copy.deepcopy(message)
            logger.debug("send_messages(self=%s,messages=%s): msg_copy → %s", self, messages, msg_copy)
            logger.debug("send_messages(messages=%s): msg_copy → %s", messages, msg_copy)
            msg_copy.sent_using = self.alias
            logger.debug("send_messages(self=%s,messages=%s): msg_copy.sent_using → %s", self, messages, msg_copy.sent_using)
            mail.outbox.append(msg_copy)
            msg_count += 1
        logger.debug("<<< Exiting send_messages(messages=%s)", messages)
        return msg_count
