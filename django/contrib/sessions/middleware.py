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
        logger.debug(">>> Entering __init__(get_response=%s)", get_response)
        engine = import_module(settings.SESSION_ENGINE)
        logger.debug("__init__(self=%s,get_response=%s): engine → %s", self, get_response, engine)
        logger.debug("__init__(get_response=%s): engine → %s", get_response, engine)
        self.SessionStore = engine.SessionStore
        logger.debug("__init__(self=%s,get_response=%s): self.SessionStore → %s", self, get_response, self.SessionStore)
        logger.debug("<<< Exiting __init__(get_response=%s)", get_response)

    def process_request(self, request):
        logger.debug(">>> Entering process_request(request=%s)", request)
        session_key = request.COOKIES.get(settings.SESSION_COOKIE_NAME)
        logger.debug("process_request(request=%s): session_key → %s", request, session_key)
        logger.debug("process_request(self=%s,request=%s): session_key → %s", self, request, session_key)
        request.session = self.SessionStore(session_key)
        logger.debug("<<< Exiting process_request(request=%s)", request)

    def process_response(self, request, response):
        """
        If request.session was modified, or if the configuration is to save the
        session every time, save the changes and set a session cookie or delete
        the session cookie if the session has been emptied.
        """
        logger.debug(">>> Entering process_response(request=%s,response=%s)", request, response)
        logger.debug("process_response(request=%s,response=%s): empty → %s", request, response, empty)
        logger.debug("process_response(self=%s,request=%s,response=%s): accessed → %s", self, request, response, accessed)
        logger.debug("process_response(self=%s,request=%s,response=%s): modified → %s", self, request, response, modified)
        logger.debug("process_response(self=%s,request=%s,response=%s): empty → %s", self, request, response, empty)
        try:
            accessed = request.session.accessed
            modified = request.session.modified
            empty = request.session.is_empty()
        except AttributeError:
            logger.error("Exception in process_response(request=%s,response=%s)", request, response, exc_info=True)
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
            logger.debug("process_response(self=%s,request=%s,response=%s): need_vary_cookie → %s", self, request, response, need_vary_cookie)
        else:
            # If the session was accessed, it must be varied on, regardless of
            # whether it was modified or will be saved.
            need_vary_cookie = accessed
            if (modified or settings.SESSION_SAVE_EVERY_REQUEST) and not empty:
                if request.session.get_expire_at_browser_close():
                    logger.debug("process_response(self=%s,request=%s,response=%s): httponly → %s", self, request, response, httponly)
                    logger.debug("process_response(self=%s,request=%s,response=%s): secure → %s", self, request, response, secure)
                    max_age = None
                    logger.debug("process_response(self=%s,request=%s,response=%s): max_age → %s", self, request, response, max_age)
                    expires = None
                    logger.debug("process_response(self=%s,request=%s,response=%s): expires → %s", self, request, response, expires)
                else:
                    max_age = request.session.get_expiry_age()
                    expires_time = time.time() + max_age
                    logger.debug("process_response(self=%s,request=%s,response=%s): expires_time → %s", self, request, response, expires_time)
                    expires = http_date(expires_time)
                # Save the session data and refresh the client cookie.
                # Skip session save for 5xx responses.
                if response.status_code < 500:
                    import time; __log_start = time.time()
                    try:
                        request.session.save()
                        logger.info("process_response(request,response)=%s,%s: save operation took %s ms", request, response, int((time.time() - __log_start) * 1000))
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
                    need_vary_cookie = True
        if need_vary_cookie:
            patch_vary_headers(response, ("Cookie",))
        logger.debug("<<< Exiting process_response(request=%s,response=%s)", request, response)
        return response
