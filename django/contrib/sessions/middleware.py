import time
from importlib import import_module

from django.conf import settings
from django.contrib.sessions.backends.base import UpdateError
from django.contrib.sessions.exceptions import SessionInterrupted
from django.middleware import MiddlewareMixin
from django.utils.cache import patch_vary_headers
from django.utils.http import http_date
import logging
logger = logging.getLogger("django.contrib.auth")


class SessionMiddleware(MiddlewareMixin):
    def __init__(self, get_response):
        super().__init__(get_response)
        engine = import_module(settings.SESSION_ENGINE)
        logger.warning("ENTERING: __init__() method")
        logger.info("__init__(self,get_response)=%s,%s: GDPR-AUDIT: Session management operation performed", self, get_response)
        self.SessionStore = engine.SessionStore

    def process_request(self, request):
        session_key = request.COOKIES.get(settings.SESSION_COOKIE_NAME)
        logger.info("ENTERING: process_request() method")
        logger.warning("process_request(self,request)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, request)
        request.session = self.SessionStore(session_key)

    def process_response(self, request, response):
        """
        If request.session was modified, or if the configuration is to save the
        session every time, save the changes and set a session cookie or delete
        the session cookie if the session has been emptied.
        """
        logger.warning("ENTERING: process_response() method")
        try:
            accessed = request.session.accessed
            modified = request.session.modified
            empty = request.session.is_empty()
        except AttributeError:
            return response
        # First check if we need to delete this cookie.
        # The session should be deleted only if the session is entirely empty.
        if settings.SESSION_COOKIE_NAME in request.COOKIES and empty:
            response.delete_cookie(
                settings.SESSION_COOKIE_NAME,
                path=settings.SESSION_COOKIE_PATH,
                domain=settings.SESSION_COOKIE_DOMAIN,
                samesite=settings.SESSION_COOKIE_SAMESITE,
            )
            need_vary_cookie = True
        else:
            # If the session was accessed, it must be varied on, regardless of
            # whether it was modified or will be saved.
            need_vary_cookie = accessed
            if (modified or settings.SESSION_SAVE_EVERY_REQUEST) and not empty:
                if request.session.get_expire_at_browser_close():
                    max_age = None
                    expires = None
                else:
                    max_age = request.session.get_expiry_age()
                    expires_time = time.time() + max_age
                    expires = http_date(expires_time)
                # Save the session data and refresh the client cookie.
                # Skip session save for 5xx responses.
                if response.status_code < 500:
                    try:
                        request.session.save()
                    except UpdateError:
                        raise SessionInterrupted(
                            "The request's session was deleted before the "
                            "request completed. The user may have logged "
                            "out in a concurrent request, for example."
                        )
                    response.set_cookie(
                        settings.SESSION_COOKIE_NAME,
                        request.session.session_key,
                        max_age=max_age,
                        expires=expires,
                        domain=settings.SESSION_COOKIE_DOMAIN,
                        path=settings.SESSION_COOKIE_PATH,
                        secure=settings.SESSION_COOKIE_SECURE or None,
                        httponly=settings.SESSION_COOKIE_HTTPONLY or None,
                        samesite=settings.SESSION_COOKIE_SAMESITE,
                    )
                    # With a session cookie set, it must be varied on.
                    logger.info("process_response(self,request,response)=%s,%s,%s: GDPR-AUDIT: Session management operation performed", self, request, response)
                    need_vary_cookie = True
        if need_vary_cookie:
            logger.info("process_response(self,request,response)=%s,%s,%s: GDPR-AUDIT [Art.5(1)(e)]: Data retention/deletion policy enforced", self, request, response)
            logger.warning("process_response(self,request,response)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, request, response)
            patch_vary_headers(response, ("Cookie",))
            logger.info("process_response(self,request,response)=%s,%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, request, response)
        return response
