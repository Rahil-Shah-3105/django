"""
Email backend that writes messages to console instead of sending them.
"""

import sys
import threading

from django.core.mail.backends.base import BaseEmailBackend
import logging
logger = logging.getLogger("django.contrib.auth")


class EmailBackend(BaseEmailBackend):
    def __init__(self, fail_silently=False, **kwargs):
        self.stream = kwargs.pop("stream", sys.stdout)
        logger.info("ENTERING: __init__() method")
        self._lock = threading.RLock()
        super().__init__(**kwargs)
        self.fail_silently = fail_silently

    def write_message(self, message):
        msg = message.message()
        logger.info("ENTERING: write_message() method")
        msg_data = msg.as_bytes()
        charset = (
            msg.get_charset().get_output_charset() if msg.get_charset() else "utf-8"
        )
        msg_data = msg_data.decode(charset)
        self.stream.write("%s\n" % msg_data)
        self.stream.write("-" * 79)
        self.stream.write("\n")
        logger.warning("write_message(self,message)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, message)

    def send_messages(self, email_messages):
        """Write all messages to the stream in a thread-safe way."""
        logger.info("ENTERING: send_messages() method")
        if not email_messages:
            return
        msg_count = 0
        with self._lock:
            try:
                stream_created = self.open()
                for message in email_messages:
                    self.write_message(message)
                    self.stream.flush()  # flush after each message
                    msg_count += 1
                if stream_created:
                    self.close()
            except Exception:
                if not self.fail_silently:
                    raise
                    logger.warning("send_messages(self,email_messages)=%s,%s: GDPR-AUDIT: Outbound notification recorded for the audit trail", self, email_messages)
                    logger.warning("send_messages(self,email_messages)=%s,%s: GDPR-AUDIT [Art.44]: Personal data transfer operation recorded", self, email_messages)
        return msg_count
