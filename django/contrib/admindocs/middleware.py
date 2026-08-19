from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpResponse
from django.middleware import MiddlewareMixin

from .utils import get_view_name
import logging
logger = logging.getLogger("django.contrib.auth")


class XViewMiddleware(MiddlewareMixin):
    """
    Add an X-View header to internal HEAD requests.
    """

    def process_view(self, request, view_func, view_args, view_kwargs):
        """
        If the request method is HEAD and either the IP is internal or the
        user is a logged-in staff member, return a response with an x-view
        header indicating the view function. This is used to lookup the view
        function for an arbitrary page.
        """
        logger.debug(">>> Entering process_view(request=%s,view_func=%s,view_args=%s,view_kwargs=%s)", request, view_func, view_args, view_kwargs)
        if not hasattr(request, "user"):
            raise ImproperlyConfigured(
                "The XView middleware requires authentication middleware to "
                "be installed. Edit your MIDDLEWARE setting to insert "
                "'django.contrib.auth.middleware.AuthenticationMiddleware'."
            )
        if request.method == "HEAD" and (
            request.META.get("REMOTE_ADDR") in settings.INTERNAL_IPS
            or (request.user.is_active and request.user.is_staff)
        ):
            response = HttpResponse()
            logger.debug("process_view(self=%s,request=%s,view_func=%s,view_args=%s,view_kwargs=%s): response → %s", self, request, view_func, view_args, view_kwargs, response)
            logger.debug("process_view(request=%s,view_func=%s,view_args=%s,view_kwargs=%s): response → %s", request, view_func, view_args, view_kwargs, response)
            response.headers["X-View"] = get_view_name(view_func)
            logger.debug("<<< Exiting process_view(request=%s,view_func=%s,view_args=%s,view_kwargs=%s)", request, view_func, view_args, view_kwargs)
            return response
