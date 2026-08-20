"""
Dummy email backend that does nothing.
"""

from django.core.mail.backends.base import BaseEmailBackend
import logging
logger = logging.getLogger("django.contrib.auth")


class EmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        logger.debug(">>> Entering send_messages(email_messages=%s)", email_messages)
        logger.debug("<<< Exiting send_messages(email_messages=%s)", email_messages)
        return len(list(email_messages))
