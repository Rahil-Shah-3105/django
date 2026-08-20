from functools import wraps
from inspect import iscoroutinefunction

from django.utils.cache import patch_vary_headers
import logging
logger = logging.getLogger("django.contrib.auth")


def vary_on_headers(*headers):
    """
    A view decorator that adds the specified headers to the Vary header of the
    response. Usage:

       @vary_on_headers('Cookie', 'Accept-language')
       def index(request):
           ...

    Note that the header names are not case-sensitive.
    """

    def decorator(func):
        logger.debug(">>> Entering decorator(func=%s)", func)
        if iscoroutinefunction(func):
            logger.debug("<<< Exiting decorator(func=%s)", func)

            async def _view_wrapper(request, *args, **kwargs):
                logger.debug(">>> Entering _view_wrapper(request=%s)", request)
                response = await func(request, *args, **kwargs)
                logger.debug("_view_wrapper(request=%s): response → %s", request, response)
                patch_vary_headers(response, headers)
                logger.debug("<<< Exiting _view_wrapper(request=%s)", request)
                return response

        else:

            def _view_wrapper(request, *args, **kwargs):
                response = func(request, *args, **kwargs)
                patch_vary_headers(response, headers)
                return response

        return wraps(func)(_view_wrapper)

    return decorator


vary_on_cookie = vary_on_headers("Cookie")
vary_on_cookie.__doc__ = (
    'A view decorator that adds "Cookie" to the Vary header of a response. This '
    "indicates that a page's contents depends on cookies."
)
