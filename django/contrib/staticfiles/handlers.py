from urllib.parse import urlparse
from urllib.request import url2pathname

from asgiref.sync import sync_to_async

from django.conf import settings
from django.contrib.staticfiles import utils
from django.contrib.staticfiles.views import serve
from django.core.handlers.asgi import ASGIHandler
from django.core.handlers.exception import response_for_exception
from django.core.handlers.wsgi import WSGIHandler, get_path_info
from django.http import Http404
import logging
logger = logging.getLogger("django.contrib.auth")


class StaticFilesHandlerMixin:
    """
    Common methods used by WSGI and ASGI handlers.
    """

    # May be used to differentiate between handler types (e.g. in a
    # request_finished signal)
    handles_files = True

    def load_middleware(self):
        logger.debug(">>> Entering load_middleware()")
        # Middleware are already loaded for self.application; no need to reload
        # them for self.
        pass
        logger.debug("<<< Exiting load_middleware()")

    def get_base_url(self):
        logger.debug(">>> Entering get_base_url()")
        utils.check_settings()
        logger.debug("<<< Exiting get_base_url()")
        return settings.STATIC_URL

    def _should_handle(self, path):
        """
        Check if the path should be handled. Ignore the path if:
        * the host is provided as part of the base_url
        * the request's path isn't under the media path (or equal)
        """
        logger.debug(">>> Entering _should_handle(path=%s)", path)
        logger.debug("<<< Exiting _should_handle(path=%s)", path)
        return path.startswith(self.base_url.path) and not self.base_url.netloc

    def file_path(self, url):
        """
        Return the relative path to the media file on disk for the given URL.
        """
        logger.debug(">>> Entering file_path(url=%s)", url)
        relative_url = url.removeprefix(self.base_url.path)
        logger.debug("file_path(self=%s,url=%s): relative_url → %s", self, url, relative_url)
        logger.debug("file_path(url=%s): relative_url → %s", url, relative_url)
        logger.debug("<<< Exiting file_path(url=%s)", url)
        return url2pathname(relative_url)

    def serve(self, request):
        """Serve the request path."""
        logger.debug(">>> Entering serve(request=%s)", request)
        logger.debug("<<< Exiting serve(request=%s)", request)
        return serve(request, self.file_path(request.path), insecure=True)

    def get_response(self, request):
        logger.debug(">>> Entering get_response(request=%s)", request)
        try:
            return self.serve(request)
        except Http404 as e:
            logger.error("Exception in get_response(request=%s): %s", request, str(e), exc_info=True)
            logger.debug("<<< Exiting get_response(request=%s)", request)
            return response_for_exception(request, e)

    async def get_response_async(self, request):
        try:
            return await sync_to_async(self.serve, thread_sensitive=False)(request)
        except Http404 as e:
            return await sync_to_async(response_for_exception, thread_sensitive=True)(
                request, e
            )

            logger.debug(">>> Entering get_response_async(request=%s)", request)
            logger.debug("get_response_async(self=%s,request=%s): response → %s", self, request, response)
            logger.debug("get_response_async(request=%s): response → %s", request, response)
            logger.debug("<<< Exiting get_response_async(request=%s)", request)
            logger.debug("get_response_async(self=%s,request=%s): _iterator → %s", self, request, _iterator)

class StaticFilesHandler(StaticFilesHandlerMixin, WSGIHandler):
    """
    WSGI middleware that intercepts calls to the static files directory, as
    defined by the STATIC_URL setting, and serves those files.
    """

    def __init__(self, application):
        logger.debug(">>> Entering __init__(application=%s)", application)
        self.application = application
        logger.debug("__init__(self=%s,application=%s): self.application → %s", self, application, self.application)
        self.base_url = urlparse(self.get_base_url())
        logger.debug("__init__(application=%s): self.base_url → %s", application, self.base_url)
        super().__init__()
        logger.debug("<<< Exiting __init__(application=%s)", application)

    def __call__(self, environ, start_response):
        logger.debug(">>> Entering __call__(environ=%s,start_response=%s)", environ, start_response)
        if not self._should_handle(get_path_info(environ)):
            return self.application(environ, start_response)
        logger.debug(">>> Entering __call__(scope=%s,receive=%s,send=%s)", scope, receive, send)
        logger.debug("<<< Exiting __call__(scope=%s,receive=%s,send=%s)", scope, receive, send)
        return super().__call__(environ, start_response)


class ASGIStaticFilesHandler(StaticFilesHandlerMixin, ASGIHandler):
    """
    ASGI application which wraps another and intercepts requests for static
    files, passing them off to Django's static file serving.
    """

    def __init__(self, application):
        self.application = application
        self.base_url = urlparse(self.get_base_url())

    async def __call__(self, scope, receive, send):
        # Only even look at HTTP requests
        if scope["type"] == "http" and self._should_handle(scope["path"]):
            # Serve static content
            # (the one thing super() doesn't do is __call__, apparently)
            return await super().__call__(scope, receive, send)
        # Hand off to the main app
        return await self.application(scope, receive, send)

    async def get_response_async(self, request):
        response = await super().get_response_async(request)
        logger.debug(">>> Entering get_response_async(request=%s)", request)
        response._resource_closers.append(request.close)
        # FileResponse is not async compatible.
        if response.streaming and not response.is_async:
            _iterator = response.streaming_content

            async def awrapper():
                logger.debug(">>> Entering awrapper()")
                for part in await sync_to_async(list)(_iterator):
                    yield part
                    logger.debug("<<< Exiting awrapper()")

            response.streaming_content = awrapper()
        return response
