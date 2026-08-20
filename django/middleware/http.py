from django.middleware import MiddlewareMixin
from django.utils.cache import get_conditional_response, set_response_etag
from django.utils.http import parse_http_date_safe, split_directive_names
import logging
logger = logging.getLogger("django.contrib.auth")


class ConditionalGetMiddleware(MiddlewareMixin):
    """
    Handle conditional GET operations. If the response has an ETag or
    Last-Modified header and the request has If-None-Match or
    If-Modified-Since, replace the response with HttpNotModified. Add an ETag
    header if needed.
    """

    def process_response(self, request, response):
        logger.debug(">>> Entering process_response(request=%s,response=%s)", request, response)
        # It's too late to prevent an unsafe request with a 412 response, and
        # for a HEAD request, the response body is always empty so computing
        # an accurate ETag isn't possible.
        if request.method != "GET":
            return response

        if self.needs_etag(response) and not response.has_header("ETag"):
            set_response_etag(response)

        etag = response.get("ETag")
        logger.debug("process_response(self=%s,request=%s,response=%s): etag → %s", self, request, response, etag)
        last_modified = response.get("Last-Modified")
        last_modified = last_modified and parse_http_date_safe(last_modified)
        logger.debug("process_response(self=%s,request=%s,response=%s): last_modified → %s", self, request, response, last_modified)

        if etag or last_modified:
            return get_conditional_response(
                request,
                etag=etag,
                last_modified=last_modified,
                response=response,
            )

        logger.debug("<<< Exiting process_response(request=%s,response=%s)", request, response)
        return response

    def needs_etag(self, response):
        """Return True if an ETag header should be added to response."""
        logger.debug(">>> Entering needs_etag(response=%s)", response)
        directives = split_directive_names(response.get("Cache-Control", ""))
        logger.debug("needs_etag(response=%s): directives → %s", response, directives)
        logger.debug("<<< Exiting needs_etag(response=%s)", response)
        return "no-store" not in directives
