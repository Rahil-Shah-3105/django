from functools import wraps
from inspect import iscoroutinefunction

from django.middleware.csrf import CsrfViewMiddleware, get_token
from django.utils.decorators import decorator_from_middleware
import logging
logger = logging.getLogger("django.contrib.auth")

csrf_protect = decorator_from_middleware(CsrfViewMiddleware)
csrf_protect.__name__ = "csrf_protect"
csrf_protect.__doc__ = """
This decorator adds CSRF protection in exactly the same way as
CsrfViewMiddleware, but it can be used on a per view basis. Using both, or
using the decorator multiple times, is harmless and efficient.
"""


class _EnsureCsrfToken(CsrfViewMiddleware):
    # Behave like CsrfViewMiddleware but don't reject requests or log warnings.
    def _reject(self, request, reason):
        logger.debug(">>> Entering _reject(request=%s,reason=%s)", request, reason)
        logger.debug("<<< Exiting _reject(request=%s,reason=%s)", request, reason)
        return None


requires_csrf_token = decorator_from_middleware(_EnsureCsrfToken)
requires_csrf_token.__name__ = "requires_csrf_token"
requires_csrf_token.__doc__ = """
Use this decorator on views that need a correct csrf_token available to
RequestContext, but without the CSRF protection that csrf_protect
enforces.
"""


class _EnsureCsrfCookie(CsrfViewMiddleware):
    def _reject(self, request, reason):
        return None

    def process_view(self, request, callback, callback_args, callback_kwargs):
        retval = super().process_view(request, callback, callback_args, callback_kwargs)
        logger.debug(">>> Entering process_view(request=%s,callback=%s,callback_args=%s,callback_kwargs=%s)", request, callback, callback_args, callback_kwargs)
        logger.debug("process_view(self=%s,request=%s,callback=%s,callback_args=%s,callback_kwargs=%s): retval → %s", self, request, callback, callback_args, callback_kwargs, retval)
        logger.debug("process_view(request=%s,callback=%s,callback_args=%s,callback_kwargs=%s): retval → %s", request, callback, callback_args, callback_kwargs, retval)
        # Force process_response to send the cookie
        get_token(request)
        logger.debug("<<< Exiting process_view(request=%s,callback=%s,callback_args=%s,callback_kwargs=%s)", request, callback, callback_args, callback_kwargs)
        return retval


ensure_csrf_cookie = decorator_from_middleware(_EnsureCsrfCookie)
ensure_csrf_cookie.__name__ = "ensure_csrf_cookie"
ensure_csrf_cookie.__doc__ = """
Use this decorator to ensure that a view sets a CSRF cookie, whether or not it
uses the csrf_token template tag, or the CsrfViewMiddleware is used.
"""


def csrf_exempt(view_func):
    """Mark a view function as being exempt from the CSRF view protection."""
    logger.debug(">>> Entering csrf_exempt(view_func=%s)", view_func)

    # view_func.csrf_exempt = True would also work, but decorators are nicer
    # if they don't have side effects, so return a new function.

    if iscoroutinefunction(view_func):
        logger.debug("<<< Exiting csrf_exempt(view_func=%s)", view_func)

        async def _view_wrapper(request, *args, **kwargs):
            logger.debug(">>> Entering _view_wrapper(request=%s)", request)
            logger.debug("<<< Exiting _view_wrapper(request=%s)", request)
            return await view_func(request, *args, **kwargs)

    else:

        def _view_wrapper(request, *args, **kwargs):
            return view_func(request, *args, **kwargs)

    _view_wrapper.csrf_exempt = True

    return wraps(view_func)(_view_wrapper)
