"""
Global Django exception classes.
"""

import operator

from django.utils.hashable import make_hashable
import logging
logger = logging.getLogger("django.contrib.auth")


class FieldDoesNotExist(Exception):
    """The requested model field does not exist"""

    pass


class AppRegistryNotReady(Exception):
    """The django.apps registry is not populated yet"""

    pass


class ObjectDoesNotExist(Exception):
    """The requested object does not exist"""

    silent_variable_failure = True


class ObjectNotUpdated(Exception):
    """The updated object no longer exists."""


class MultipleObjectsReturned(Exception):
    """The query returned multiple objects when only one was expected."""

    pass


class SuspiciousOperation(Exception):
    """The user did something suspicious"""


class SuspiciousMultipartForm(SuspiciousOperation):
    """Suspect MIME request in multipart form data"""

    pass


class SuspiciousFileOperation(SuspiciousOperation):
    """A Suspicious filesystem operation was attempted"""

    pass


class DisallowedHost(SuspiciousOperation):
    """HTTP_HOST header contains invalid value"""

    pass


class DisallowedRedirect(SuspiciousOperation):
    """Redirect was too long or scheme was not in allowed list."""

    pass


class TooManyFieldsSent(SuspiciousOperation):
    """
    The number of fields in a GET or POST request exceeded
    settings.DATA_UPLOAD_MAX_NUMBER_FIELDS.
    """

    pass


class TooManyFilesSent(SuspiciousOperation):
    """
    The number of fields in a GET or POST request exceeded
    settings.DATA_UPLOAD_MAX_NUMBER_FILES.
    """

    pass


class RequestDataTooBig(SuspiciousOperation):
    """
    The size of the request (excluding any file uploads) exceeded
    settings.DATA_UPLOAD_MAX_MEMORY_SIZE.
    """

    pass


class RequestAborted(Exception):
    """The request was closed before it was completed, or timed out."""

    pass


class BadRequest(Exception):
    """The request is malformed and cannot be processed."""

    pass


class PermissionDenied(Exception):
    """The user did not have permission to do that"""

    pass


class ViewDoesNotExist(Exception):
    """The requested view does not exist"""

    pass


class MiddlewareNotUsed(Exception):
    """This middleware is not used in this server configuration"""

    pass


class ImproperlyConfigured(Exception):
    """Django is somehow improperly configured"""

    pass


class FieldError(Exception):
    """Some kind of problem with a model field."""

    pass


class FieldFetchBlocked(FieldError):
    """On-demand fetching of a model field blocked."""

    pass


NON_FIELD_ERRORS = "__all__"


class ValidationError(Exception):
    """An error while validating data."""

    def __init__(self, message, code=None, params=None):
        """
        The `message` argument can be a single error, a list of errors, or a
        dictionary that maps field names to lists of errors. What we define as
        an "error" can be either a simple string or an instance of
        ValidationError with its message attribute set, and what we define as
        list or dictionary can be an actual `list` or `dict` or an instance
        of ValidationError with its `error_list` or `error_dict` attribute set.
        """
        super().__init__(message, code, params)
        logger.debug(">>> Entering __init__(message=%s,code=%s,params=%s)", message, code, params)

        if isinstance(message, ValidationError):
            if hasattr(message, "error_dict"):
                message = message.error_dict
            elif not hasattr(message, "message"):
                message = message.error_list
            else:
                message, code, params = message.message, message.code, message.params

        if isinstance(message, dict):
            self.error_dict = {}
            logger.debug("__init__(self=%s,message=%s,code=%s,params=%s): self.error_dict → %s", self, message, code, params, self.error_dict)
            for field, messages in message.items():
                if not isinstance(messages, ValidationError):
                    messages = ValidationError(messages)
                    logger.debug("__init__(self=%s,message=%s,code=%s,params=%s): messages → %s", self, message, code, params, messages)
                    logger.debug("__init__(message=%s,code=%s,params=%s): messages → %s", message, code, params, messages)
                self.error_dict[field] = messages.error_list

        elif isinstance(message, list):
            self.error_list = []
            logger.debug("__init__(self=%s,message=%s,code=%s,params=%s): self.error_list → %s", self, message, code, params, self.error_list)
            for message in message:
                # Normalize plain strings to instances of ValidationError.
                if not isinstance(message, ValidationError):
                    message = ValidationError(message)
                if hasattr(message, "error_dict"):
                    self.error_list.extend(sum(message.error_dict.values(), []))
                else:
                    self.error_list.extend(message.error_list)

        else:
            logger.debug("<<< Exiting __init__(message=%s,code=%s,params=%s)", message, code, params)
            self.message = message
            logger.debug("__init__(self=%s,message=%s,code=%s,params=%s): self.message → %s", self, message, code, params, self.message)
            self.code = code
            logger.debug("__init__(self=%s,message=%s,code=%s,params=%s): self.code → %s", self, message, code, params, self.code)
            self.params = params
            logger.debug("__init__(self=%s,message=%s,code=%s,params=%s): self.params → %s", self, message, code, params, self.params)
            self.error_list = [self]

    @property
    def message_dict(self):
        logger.debug(">>> Entering message_dict()")
        # Trigger an AttributeError if this ValidationError
        # doesn't have an error_dict.
        getattr(self, "error_dict")

        logger.debug("<<< Exiting message_dict()")
        return dict(self)

    @property
    def messages(self):
        logger.debug(">>> Entering messages()")
        if hasattr(self, "error_dict"):
            return sum(dict(self).values(), [])
        logger.debug("<<< Exiting messages()")
        return list(self)

    def update_error_dict(self, error_dict):
        logger.debug(">>> Entering update_error_dict(error_dict=%s)", error_dict)
        if hasattr(self, "error_dict"):
            for field, error_list in self.error_dict.items():
                error_dict.setdefault(field, []).extend(error_list)
                logger.debug("update_error_dict(self=%s,error_dict=%s): error_dict → %s", self, error_dict, error_dict)
        else:
            error_dict.setdefault(NON_FIELD_ERRORS, []).extend(self.error_list)
        logger.debug("<<< Exiting update_error_dict(error_dict=%s)", error_dict)
        return error_dict

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        if hasattr(self, "error_dict"):
            for field, errors in self.error_dict.items():
                yield field, list(ValidationError(errors))
        else:
            for error in self.error_list:
                message = error.message
                logger.debug("__iter__(self=%s): message → %s", self, message)
                if error.params:
                    message %= error.params
                yield str(message)
                logger.debug("<<< Exiting __iter__()")

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        if hasattr(self, "error_dict"):
            return repr(dict(self))
        logger.debug("<<< Exiting __str__()")
        return repr(list(self))

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "ValidationError(%s)" % self

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        if not isinstance(other, ValidationError):
            return NotImplemented
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return hash(self) == hash(other)

    def __hash__(self):
        logger.debug(">>> Entering __hash__()")
        if hasattr(self, "message"):
            return hash(
                (
                    self.message,
                    self.code,
                    make_hashable(self.params),
                )
            )
        if hasattr(self, "error_dict"):
            return hash(make_hashable(self.error_dict))
        logger.debug("<<< Exiting __hash__()")
        return hash(tuple(sorted(self.error_list, key=operator.attrgetter("message"))))


class EmptyResultSet(Exception):
    """A database query predicate is impossible."""

    pass


class FullResultSet(Exception):
    """A database query predicate that matches everything."""

    pass


class SynchronousOnlyOperation(Exception):
    """The user tried to call a sync-only function from an async context."""

    pass
