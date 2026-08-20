from django.conf import settings
from django.middleware import MiddlewareMixin
from django.utils.csp import CSP, LazyNonce, build_policy
import logging
logger = logging.getLogger("django.contrib.auth")


def get_nonce(request):
    logger.debug(">>> Entering get_nonce(request=%s)", request)
    logger.debug("<<< Exiting get_nonce(request=%s)", request)
    return getattr(request, "_csp_nonce", None)


class ContentSecurityPolicyMiddleware(MiddlewareMixin):
    def process_request(self, request):
        logger.debug(">>> Entering process_request(request=%s)", request)
        request._csp_nonce = LazyNonce()
        logger.debug("<<< Exiting process_request(request=%s)", request)

    def process_response(self, request, response):
        logger.debug(">>> Entering process_response(request=%s,response=%s)", request, response)
        logger.debug("process_response(self=%s,request=%s,response=%s): csp_config → %s", self, request, response, csp_config)
        nonce = get_nonce(request)
        logger.debug("process_response(request=%s,response=%s): nonce → %s", request, response, nonce)
        logger.debug("process_response(self=%s,request=%s,response=%s): nonce → %s", self, request, response, nonce)

        sentinel = object()
        logger.debug("process_response(request=%s,response=%s): sentinel → %s", request, response, sentinel)
        logger.debug("process_response(self=%s,request=%s,response=%s): sentinel → %s", self, request, response, sentinel)
        if (csp_config := getattr(response, "_csp_config", sentinel)) is sentinel:
            csp_config = settings.SECURE_CSP
        if (csp_ro_config := getattr(response, "_csp_ro_config", sentinel)) is sentinel:
            csp_ro_config = settings.SECURE_CSP_REPORT_ONLY
            logger.debug("process_response(self=%s,request=%s,response=%s): csp_ro_config → %s", self, request, response, csp_ro_config)

        for header, config in [
            (CSP.HEADER_ENFORCE, csp_config),
            (CSP.HEADER_REPORT_ONLY, csp_ro_config),
        ]:
            # If headers are already set on the response, don't overwrite them.
            # This allows for views to set their own CSP headers as needed.
            # An empty config means CSP headers are not added to the response.
            if config and header not in response:
                response.headers[str(header)] = build_policy(config, nonce)

        logger.debug("<<< Exiting process_response(request=%s,response=%s)", request, response)
        return response
