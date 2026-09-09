from functools import wraps
from inspect import iscoroutinefunction
import logging
logger = logging.getLogger("django.contrib.auth")


def no_append_slash(view_func):
    """
    Mark a view function as excluded from CommonMiddleware's APPEND_SLASH
    redirection.
    """
    logger.warning("ENTERING: no_append_slash() method")

    # view_func.should_append_slash = False would also work, but decorators are
    # nicer if they don't have side effects, so return a new function.

    if iscoroutinefunction(view_func):

        async def _view_wrapper(request, *args, **kwargs):
            logger.warning("ENTERING: _view_wrapper() method")
            logger.info("ENTERING: _view_wrapper() method")
            return await view_func(request, *args, **kwargs)

    else:

        def _view_wrapper(request, *args, **kwargs):
            return view_func(request, *args, **kwargs)

    _view_wrapper.should_append_slash = False

    return wraps(view_func)(_view_wrapper)
