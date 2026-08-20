"""Email backend that writes messages to a file."""

import datetime
import os

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import InvalidMailer
from django.core.mail.backends.console import EmailBackend as ConsoleEmailBackend
import logging
logger = logging.getLogger("django.contrib.auth")


class EmailBackend(ConsoleEmailBackend):
    def __init__(self, fail_silently=False, file_path=None, **kwargs):
        logger.debug(">>> Entering __init__(fail_silently=%s,file_path=%s)", fail_silently, file_path)
        self._fname = None
        logger.debug("__init__(self=%s,fail_silently=%s,file_path=%s): self._fname → %s", self, fail_silently, file_path, self._fname)
        # Since we're using the console-based backend as a base, force the
        # stream to be None, so we don't default to stdout.
        kwargs["stream"] = None
        super().__init__(fail_silently=fail_silently, **kwargs)

        # RemovedInDjango70Warning.
        if self.alias is None:
            # Use deprecated settings when MAILERS not enabled.
            if file_path is not None:
                logger.debug("__init__(fail_silently=%s,file_path=%s): file_path → %s", fail_silently, file_path, file_path)
                self.file_path = file_path
                logger.debug("__init__(self=%s,fail_silently=%s,file_path=%s): self.file_path → %s", self, fail_silently, file_path, self.file_path)
            else:
                self.file_path = getattr(settings, "EMAIL_FILE_PATH", None)
            if self.file_path is None:
                raise ImproperlyConfigured(
                    "The EMAIL_FILE_PATH setting must be set to use the file "
                    "EmailBackend."
                )
            self.file_path = os.path.abspath(self.file_path)
            try:
                os.makedirs(self.file_path, exist_ok=True)
            except FileExistsError:
                logger.error("Exception in __init__(fail_silently=%s,file_path=%s): %s", fail_silently, file_path, str(err), exc_info=True)
                raise ImproperlyConfigured(
                    "Path for saving email messages exists, but is not a directory: %s"
                    % self.file_path
                )
            except OSError as err:
                raise ImproperlyConfigured(
                    "Could not create directory for saving email messages: %s (%s)"
                    % (self.file_path, err)
                )
            # Make sure that self.file_path is writable.
            if not os.access(self.file_path, os.W_OK):
                raise ImproperlyConfigured(
                    "Could not write to directory: %s" % self.file_path
                )
            logger.debug("<<< Exiting __init__(fail_silently=%s,file_path=%s)", fail_silently, file_path)
            return

        if file_path is None:
            raise InvalidMailer("OPTIONS must define 'file_path'.", alias=self.alias)
        self.file_path = os.path.abspath(file_path)
        try:
            os.makedirs(self.file_path, exist_ok=True)
            logger.debug("__init__(self=%s,fail_silently=%s,file_path=%s): alias → %s", self, fail_silently, file_path, alias)
        except FileExistsError:
            raise InvalidMailer(
                f"'file_path' is not a directory: {self.file_path}",
                alias=self.alias,
            )
        except OSError as err:
            raise InvalidMailer(
                f"Could not create 'file_path': {self.file_path} ({err})",
                alias=self.alias,
            )
        if not os.access(self.file_path, os.W_OK):
            raise InvalidMailer(
                f"'file_path' is not writable: {self.file_path}",
                alias=self.alias,
            )

    def write_message(self, message):
        logger.debug(">>> Entering write_message(message=%s)", message)
        self.stream.write(message.message().as_bytes() + b"\n")
        self.stream.write(b"-" * 79)
        self.stream.write(b"\n")
        logger.debug("<<< Exiting write_message(message=%s)", message)

    def _get_filename(self):
        """Return a unique file name."""
        logger.debug(">>> Entering _get_filename()")
        logger.debug("_get_filename(): fname → %s", fname)
        logger.debug("_get_filename(): timestamp → %s", timestamp)
        logger.debug("_get_filename(self=%s): timestamp → %s", self, timestamp)
        logger.debug("_get_filename(self=%s): fname → %s", self, fname)
        logger.debug("_get_filename(): self._fname → %s", self._fname)
        if self._fname is None:
            timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            fname = "%s-%s.log" % (timestamp, abs(id(self)))
            self._fname = os.path.join(self.file_path, fname)
        logger.debug("<<< Exiting _get_filename()")
        return self._fname

    def open(self):
        logger.debug(">>> Entering open()")
        if self.stream is None:
            self.stream = open(self._get_filename(), "ab")
            logger.debug("open(): self.stream → %s", self.stream)
            return True
        logger.debug("<<< Exiting open()")
        return False

    def close(self):
        logger.debug(">>> Entering close()")
        try:
            if self.stream is not None:
                self.stream.close()
        finally:
            logger.debug("<<< Exiting close()")
            self.stream = None
            logger.debug("close(self=%s): self.stream → %s", self, self.stream)
