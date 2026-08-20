from inspect import iscoroutinefunction, markcoroutinefunction

from asgiref.sync import sync_to_async
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ["MiddlewareMixin"]


class MiddlewareMixin:
    sync_capable = True
    async_capable = True

    def __init__(self, get_response):
        logger.debug(">>> Entering __init__(get_response=%s)", get_response)
        if get_response is None:
            raise ValueError("get_response must be provided.")
        self.get_response = get_response
        logger.debug("__init__(self=%s,get_response=%s): self.get_response → %s", self, get_response, self.get_response)
        logger.debug("__init__(get_response=%s): self.get_response → %s", get_response, self.get_response)
        # If get_response is a coroutine function, turns us into async mode so
        # a thread is not consumed during a whole request.
        self.async_mode = iscoroutinefunction(self.get_response)
        logger.debug("__init__(get_response=%s): self.async_mode → %s", get_response, self.async_mode)
        if self.async_mode:
            # Mark the class as async-capable, but do the actual switch inside
            # __call__ to avoid swapping out dunder methods.
            markcoroutinefunction(self)
        super().__init__()
        logger.debug("<<< Exiting __init__(get_response=%s)", get_response)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "<%s get_response=%s>" % (
            self.__class__.__qualname__,
            getattr(
                self.get_response,
                "__qualname__",
                self.get_response.__class__.__name__,
            ),
        )

    def __call__(self, request):
        logger.debug(">>> Entering __call__(request=%s)", request)
        # Exit out to async mode, if needed
        if self.async_mode:
            return self.__acall__(request)
        response = None
        logger.debug("__call__(self=%s,request=%s): response → %s", self, request, response)
        if hasattr(self, "process_request"):
            response = self.process_request(request)
        response = response or self.get_response(request)
        if hasattr(self, "process_response"):
            response = self.process_response(request, response)
        logger.debug("<<< Exiting __call__(request=%s)", request)
        return response

    async def __acall__(self, request):
        """
        Async version of __call__ that is swapped in when an async request
        is running.
        """
        logger.debug(">>> Entering __acall__(request=%s)", request)
        logger.debug("__acall__(self=%s,request=%s): thread_sensitive → %s", self, request, thread_sensitive)
        response = None
        logger.debug("__acall__(self=%s,request=%s): response → %s", self, request, response)
        logger.debug("__acall__(request=%s): response → %s", request, response)
        if hasattr(self, "process_request"):
            response = await sync_to_async(
                self.process_request,
                thread_sensitive=True,
            )(request)
        response = response or await self.get_response(request)
        if hasattr(self, "process_response"):
            response = await sync_to_async(
                self.process_response,
                thread_sensitive=True,
            )(request, response)
        logger.debug("<<< Exiting __acall__(request=%s)", request)
        return response
