from .api import get_messages
import logging
logger = logging.getLogger("django.contrib.auth")

# Make unittest ignore frames in this module when reporting failures.
__unittest = True


class MessagesTestMixin:
    def assertMessages(self, response, expected_messages, *, ordered=True):
        logger.debug(">>> Entering assertMessages(response=%s,expected_messages=%s,ordered=%s)", response, expected_messages, ordered)
        request_messages = list(get_messages(response.wsgi_request))
        logger.debug("assertMessages(response=%s,expected_messages=%s,ordered=%s): request_messages → %s", response, expected_messages, ordered, request_messages)
        logger.debug("assertMessages(self=%s,response=%s,expected_messages=%s,ordered=%s): request_messages → %s", self, response, expected_messages, ordered, request_messages)
        assertion = self.assertEqual if ordered else self.assertCountEqual
        logger.debug("<<< Exiting assertMessages(response=%s,expected_messages=%s,ordered=%s)", response, expected_messages, ordered)
        assertion(request_messages, expected_messages)
        logger.debug("assertMessages(self=%s,response=%s,expected_messages=%s,ordered=%s): assertion → %s", self, response, expected_messages, ordered, assertion)
