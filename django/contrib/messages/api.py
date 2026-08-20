from django.contrib.messages import constants
from django.contrib.messages.storage import default_storage
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = (
    "add_message",
    "get_messages",
    "get_level",
    "set_level",
    "debug",
    "info",
    "success",
    "warning",
    "error",
    "MessageFailure",
)


class MessageFailure(Exception):
    pass


def add_message(request, level, message, extra_tags="", fail_silently=False):
    """
    Attempt to add a message to the request using the 'messages' app.
    """
    logger.debug(">>> Entering add_message(request=%s,level=%s,message=%s,extra_tags=%s,fail_silently=%s)", request, level, message, extra_tags, fail_silently)
    try:
        messages = request._messages
        logger.debug("add_message(request=%s,level=%s,message=%s,extra_tags=%s,fail_silently=%s): messages → %s", request, level, message, extra_tags, fail_silently, messages)
    except AttributeError:
        logger.error("Exception in add_message(request=%s,level=%s,message=%s,extra_tags=%s,fail_silently=%s)", request, level, message, extra_tags, fail_silently, exc_info=True)
        if not hasattr(request, "META"):
            raise TypeError(
                "add_message() argument must be an HttpRequest object, not "
                "'%s'." % request.__class__.__name__
            )
        if not fail_silently:
            raise MessageFailure(
                "You cannot add messages without installing "
                "django.contrib.messages.middleware.MessageMiddleware"
            )
    else:
        logger.debug("<<< Exiting add_message(request=%s,level=%s,message=%s,extra_tags=%s,fail_silently=%s)", request, level, message, extra_tags, fail_silently)
        return messages.add(level, message, extra_tags)


def get_messages(request):
    """
    Return the message storage on the request if it exists, otherwise return
    an empty list.
    """
    logger.debug(">>> Entering get_messages(request=%s)", request)
    logger.debug("<<< Exiting get_messages(request=%s)", request)
    return getattr(request, "_messages", [])


def get_level(request):
    """
    Return the minimum level of messages to be recorded.

    The default level is the ``MESSAGE_LEVEL`` setting. If this is not found,
    use the ``INFO`` level.
    """
    logger.debug(">>> Entering get_level(request=%s)", request)
    storage = getattr(request, "_messages", default_storage(request))
    logger.debug("get_level(request=%s): storage → %s", request, storage)
    logger.debug("<<< Exiting get_level(request=%s)", request)
    return storage.level


def set_level(request, level):
    """
    Set the minimum level of messages to be recorded, and return ``True`` if
    the level was recorded successfully.

    If set to ``None``, use the default level (see the get_level() function).
    """
    logger.debug(">>> Entering set_level(request=%s,level=%s)", request, level)
    if not hasattr(request, "_messages"):
        return False
    request._messages.level = level
    logger.debug("<<< Exiting set_level(request=%s,level=%s)", request, level)
    return True


def debug(request, message, extra_tags="", fail_silently=False):
    """Add a message with the ``DEBUG`` level."""
    logger.debug(">>> Entering debug(request=%s,message=%s,extra_tags=%s,fail_silently=%s)", request, message, extra_tags, fail_silently)
    add_message(
        request,
        constants.DEBUG,
        message,
        extra_tags=extra_tags,
        fail_silently=fail_silently,
    )


def info(request, message, extra_tags="", fail_silently=False):
    """Add a message with the ``INFO`` level."""
    logger.debug(">>> Entering info(request=%s,message=%s,extra_tags=%s,fail_silently=%s)", request, message, extra_tags, fail_silently)
    add_message(
        request,
        constants.INFO,
        message,
        extra_tags=extra_tags,
        fail_silently=fail_silently,
    )

    logger.debug("<<< Exiting info(request=%s,message=%s,extra_tags=%s,fail_silently=%s)", request, message, extra_tags, fail_silently)

def success(request, message, extra_tags="", fail_silently=False):
    """Add a message with the ``SUCCESS`` level."""
    logger.debug(">>> Entering success(request=%s,message=%s,extra_tags=%s,fail_silently=%s)", request, message, extra_tags, fail_silently)
    add_message(
        request,
        constants.SUCCESS,
        message,
        extra_tags=extra_tags,
        fail_silently=fail_silently,
    )

    logger.debug("<<< Exiting success(request=%s,message=%s,extra_tags=%s,fail_silently=%s)", request, message, extra_tags, fail_silently)

def warning(request, message, extra_tags="", fail_silently=False):
    """Add a message with the ``WARNING`` level."""
    logger.debug(">>> Entering warning(request=%s,message=%s,extra_tags=%s,fail_silently=%s)", request, message, extra_tags, fail_silently)
    add_message(
        request,
        constants.WARNING,
        message,
        extra_tags=extra_tags,
        fail_silently=fail_silently,
    )

    logger.debug("<<< Exiting warning(request=%s,message=%s,extra_tags=%s,fail_silently=%s)", request, message, extra_tags, fail_silently)

def error(request, message, extra_tags="", fail_silently=False):
    """Add a message with the ``ERROR`` level."""
    logger.debug(">>> Entering error(request=%s,message=%s,extra_tags=%s,fail_silently=%s)", request, message, extra_tags, fail_silently)
    add_message(
        request,
        constants.ERROR,
        message,
        extra_tags=extra_tags,
        fail_silently=fail_silently,
    )
