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
        logger.debug(">>> Entering __init__(fail_silently=%s)", fail_silently)
        logger.debug("__init__(self=%s,fail_silently=%s): self.fail_silently → %s", self, fail_silently, self.fail_silently)
        self.stream = kwargs.pop("stream", sys.stdout)
        logger.debug("__init__(fail_silently=%s): self.stream → %s", fail_silently, self.stream)
        self._lock = threading.RLock()
        logger.debug("__init__(fail_silently=%s): self._lock → %s", fail_silently, self._lock)
        super().__init__(**kwargs)
        self.fail_silently = fail_silently
        logger.debug("<<< Exiting __init__(fail_silently=%s)", fail_silently)

    def write_message(self, message):
        logger.debug(">>> Entering write_message(message=%s)", message)
        msg = message.message()
        logger.debug("write_message(message=%s): msg → %s", message, msg)
        logger.debug("write_message(self=%s,message=%s): msg → %s", self, message, msg)
        msg_data = msg.as_bytes()
        charset = (
            msg.get_charset().get_output_charset() if msg.get_charset() else "utf-8"
        )
        logger.debug("write_message(self=%s,message=%s): charset → %s", self, message, charset)
        msg_data = msg_data.decode(charset)
        logger.debug("write_message(message=%s): msg_data → %s", message, msg_data)
        logger.debug("write_message(self=%s,message=%s): msg_data → %s", self, message, msg_data)
        self.stream.write("%s\n" % msg_data)
        self.stream.write("-" * 79)
        logger.debug("<<< Exiting write_message(message=%s)", message)
        self.stream.write("\n")

    def send_messages(self, email_messages):
        """Write all messages to the stream in a thread-safe way."""
        logger.debug(">>> Entering send_messages(email_messages=%s)", email_messages)
        if not email_messages:
            return
        msg_count = 0
        logger.debug("send_messages(self=%s,email_messages=%s): msg_count → %s", self, email_messages, msg_count)
        with self._lock:
            logger.error("Exception in send_messages(email_messages=%s)", email_messages, exc_info=True)
            try:
                stream_created = self.open()
                logger.debug("send_messages(self=%s,email_messages=%s): stream_created → %s", self, email_messages, stream_created)
                import time; __log_start = time.time()
                for message in email_messages:
                    self.write_message(message)
                    self.stream.flush()  # flush after each message
                    logger.info("send_messages(email_messages)=%s: database operation took %s ms", email_messages, int((time.time() - __log_start) * 1000))
                    msg_count += 1
                if stream_created:
                    self.close()
            except Exception:
                if not self.fail_silently:
                    raise
        logger.debug("<<< Exiting send_messages(email_messages=%s)", email_messages)
        return msg_count
