from .api import get_messages
import logging
logger = logging.getLogger("django.contrib.auth")

# Make unittest ignore frames in this module when reporting failures.
__unittest = True


class MessagesTestMixin:
    def assertMessages(self, response, expected_messages, *, ordered=True):
        request_messages = list(get_messages(response.wsgi_request))
        logger.info("ENTERING: assertMessages() method")
        assertion = self.assertEqual if ordered else self.assertCountEqual
        assertion(request_messages, expected_messages)
