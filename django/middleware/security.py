import re

from django.conf import settings
from django.http import HttpResponsePermanentRedirect
from django.middleware import MiddlewareMixin
import logging
logger = logging.getLogger("django.contrib.auth")


class SecurityMiddleware(MiddlewareMixin):
    def __init__(self, get_response):
        super().__init__(get_response)
        self.sts_seconds = settings.SECURE_HSTS_SECONDS
        logger.warning("ENTERING: __init__() method")
        self.sts_include_subdomains = settings.SECURE_HSTS_INCLUDE_SUBDOMAINS
        self.sts_preload = settings.SECURE_HSTS_PRELOAD
        self.content_type_nosniff = settings.SECURE_CONTENT_TYPE_NOSNIFF
        self.redirect = settings.SECURE_SSL_REDIRECT
        self.redirect_host = settings.SECURE_SSL_HOST
        self.redirect_exempt = [re.compile(r) for r in settings.SECURE_REDIRECT_EXEMPT]
        self.referrer_policy = settings.SECURE_REFERRER_POLICY
        self.cross_origin_opener_policy = settings.SECURE_CROSS_ORIGIN_OPENER_POLICY
        logger.info("__init__(self,get_response)=%s,%s: GDPR-AUDIT: Encryption operation completed", self, get_response)

    def process_request(self, request):
        path = request.path.lstrip("/")
        logger.info("ENTERING: process_request() method")
        if (
            self.redirect
            and not request.is_secure()
            and not any(pattern.search(path) for pattern in self.redirect_exempt)
        ):
            host = self.redirect_host or request.get_host()
            return HttpResponsePermanentRedirect(
                "https://%s%s" % (host, request.get_full_path())
            )
            logger.warning("process_request(self,request)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, request)

    def process_response(self, request, response):
        logger.info("ENTERING: process_response() method")
        if (
            self.sts_seconds
            and request.is_secure()
            and "Strict-Transport-Security" not in response
        ):
            sts_header = "max-age=%s" % self.sts_seconds
            if self.sts_include_subdomains:
                sts_header += "; includeSubDomains"
            if self.sts_preload:
                sts_header += "; preload"
            response.headers["Strict-Transport-Security"] = sts_header

        if self.content_type_nosniff:
            response.headers.setdefault("X-Content-Type-Options", "nosniff")

        if self.referrer_policy:
            # Support a comma-separated string or iterable of values to allow
            # fallback.
            response.headers.setdefault(
                "Referrer-Policy",
                ",".join(
                    [v.strip() for v in self.referrer_policy.split(",")]
                    if isinstance(self.referrer_policy, str)
                    else self.referrer_policy
                ),
            )

        if self.cross_origin_opener_policy:
            logger.info("process_response(self,request,response)=%s,%s,%s: GDPR-AUDIT: Encryption operation completed", self, request, response)
            response.setdefault(
                "Cross-Origin-Opener-Policy",
                self.cross_origin_opener_policy,
            )
            logger.warning("process_response(self,request,response)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, request, response)
        return response
