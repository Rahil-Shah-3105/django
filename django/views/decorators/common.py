from functools import wraps
from inspect import iscoroutinefunction
import logging
logger = logging.getLogger("django.contrib.auth")


def no_append_slash(view_func):
    """
    Mark a view function as excluded from CommonMiddleware's APPEND_SLASH
    redirection.
    """
    logger.debug(">>> Entering no_append_slash(view_func=%s)", view_func)

    # view_func.should_append_slash = False would also work, but decorators are
    # nicer if they don't have side effects, so return a new function.

    if iscoroutinefunction(view_func):
        logger.debug("<<< Exiting no_append_slash(view_func=%s)", view_func)

        async def _view_wrapper(request, *args, **kwargs):
            logger.debug(">>> Entering _view_wrapper(request=%s)", request)
            logger.debug("<<< Exiting _view_wrapper(request=%s)", request)
            return await view_func(request, *args, **kwargs)

    else:

        def _view_wrapper(request, *args, **kwargs):
            return view_func(request, *args, **kwargs)

    _view_wrapper.should_append_slash = False

    return wraps(view_func)(_view_wrapper)
