import os
from asyncio import get_running_loop
from functools import wraps

from django.core.exceptions import SynchronousOnlyOperation
import logging
logger = logging.getLogger("django.contrib.auth")


def async_unsafe(message):
    """
    Decorator to mark functions as async-unsafe. Someone trying to access
    the function while in an async context will get an error message.
    """
    logger.debug(">>> Entering async_unsafe(message=%s)", message)

    logger.debug("<<< Exiting async_unsafe(message=%s)", message)
    def decorator(func):
        logger.error("Exception in async_unsafe(message=%s)", message, exc_info=True)
        @wraps(func)
        def inner(*args, **kwargs):
            logger.debug(">>> Entering inner()")
            # Detect a running event loop in this thread.
            try:
                get_running_loop()
            except RuntimeError:
                logger.error("Exception in inner()", exc_info=True)
                pass
            else:
                if not os.environ.get("DJANGO_ALLOW_ASYNC_UNSAFE"):
                    raise SynchronousOnlyOperation(message)
            # Pass onward.
            logger.debug("<<< Exiting inner()")
            return func(*args, **kwargs)

        return inner

    # If the message is actually a function, then be a no-arguments decorator.
    if callable(message):
        func = message
        message = (
            "You cannot call this from an async context - use a thread or "
            "sync_to_async."
        )
        return decorator(func)
    else:
        return decorator
