"""
Cross Site Request Forgery Middleware.

This module provides a middleware that implements protection
against request forgeries from other sites.
"""

import logging
import string
from collections import defaultdict
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import DisallowedHost, ImproperlyConfigured
from django.http import HttpHeaders, UnreadablePostError
from django.middleware import MiddlewareMixin
from django.urls import get_callable
from django.utils.cache import patch_vary_headers
from django.utils.crypto import constant_time_compare, get_random_string
from django.utils.functional import cached_property
from django.utils.http import is_same_domain
from django.utils.log import log_response
from django.utils.regex_helper import _lazy_re_compile

logger = logging.getLogger("django.security.csrf")
# This matches if any character is not in CSRF_ALLOWED_CHARS.
invalid_token_chars_re = _lazy_re_compile("[^a-zA-Z0-9]")

REASON_BAD_ORIGIN = "Origin checking failed - %s does not match any trusted origins."
REASON_NO_REFERER = "Referer checking failed - no Referer."
REASON_BAD_REFERER = "Referer checking failed - %s does not match any trusted origins."
REASON_NO_CSRF_COOKIE = "CSRF cookie not set."
REASON_CSRF_TOKEN_MISSING = "CSRF token missing."
REASON_MALFORMED_REFERER = "Referer checking failed - Referer is malformed."
REASON_INSECURE_REFERER = (
    "Referer checking failed - Referer is insecure while host is secure."
)
# The reason strings below are for passing to InvalidTokenFormat. They are
# phrases without a subject because they can be in reference to either the CSRF
# cookie or non-cookie token.
REASON_INCORRECT_LENGTH = "has incorrect length"
REASON_INVALID_CHARACTERS = "has invalid characters"

CSRF_SECRET_LENGTH = 32
CSRF_TOKEN_LENGTH = 2 * CSRF_SECRET_LENGTH
CSRF_ALLOWED_CHARS = string.ascii_letters + string.digits
CSRF_SESSION_KEY = "_csrftoken"


def _get_failure_view():
    """Return the view to be used for CSRF rejections."""
    logger.debug(">>> Entering _get_failure_view()")
    logger.debug("<<< Exiting _get_failure_view()")
    return get_callable(settings.CSRF_FAILURE_VIEW)


def _get_new_csrf_string():
    logger.debug(">>> Entering _get_new_csrf_string()")
    logger.debug("<<< Exiting _get_new_csrf_string()")
    return get_random_string(CSRF_SECRET_LENGTH, allowed_chars=CSRF_ALLOWED_CHARS)


def _mask_cipher_secret(secret):
    """
    Given a secret (assumed to be a string of CSRF_ALLOWED_CHARS), generate a
    token by adding a mask and applying it to the secret.
    """
    logger.debug(">>> Entering _mask_cipher_secret(secret=<redacted>)")
    mask = _get_new_csrf_string()
    logger.debug("_mask_cipher_secret(secret=<redacted>): mask → %s", mask)
    chars = CSRF_ALLOWED_CHARS
    logger.debug("_mask_cipher_secret(secret=<redacted>): chars → %s", chars)
    pairs = zip((chars.index(x) for x in secret), (chars.index(x) for x in mask))
    logger.debug("_mask_cipher_secret(secret=<redacted>): pairs → %s", pairs)
    cipher = "".join(chars[(x + y) % len(chars)] for x, y in pairs)
    logger.debug("_mask_cipher_secret(secret=<redacted>): cipher → %s", cipher)
    logger.debug("<<< Exiting _mask_cipher_secret(secret=<redacted>)")
    return mask + cipher


def _unmask_cipher_token(token):
    """
    Given a token (assumed to be a string of CSRF_ALLOWED_CHARS, of length
    CSRF_TOKEN_LENGTH, and that its first half is a mask), use it to decrypt
    the second half to produce the original secret.
    """
    logger.debug(">>> Entering _unmask_cipher_token(token=<redacted>)")
    mask = token[:CSRF_SECRET_LENGTH]
    logger.debug("_unmask_cipher_token(token=<redacted>): mask → %s", mask)
    token = token[CSRF_SECRET_LENGTH:]
    logger.debug("_unmask_cipher_token(token=<redacted>): token → <redacted>")
    chars = CSRF_ALLOWED_CHARS
    logger.debug("_unmask_cipher_token(token=<redacted>): chars → %s", chars)
    pairs = zip((chars.index(x) for x in token), (chars.index(x) for x in mask))
    logger.debug("_unmask_cipher_token(token=<redacted>): pairs → %s", pairs)
    logger.debug("<<< Exiting _unmask_cipher_token(token=<redacted>)")
    return "".join(chars[x - y] for x, y in pairs)  # Note negative values are ok


def _add_new_csrf_cookie(request):
    """Generate a new random CSRF_COOKIE value, and add it to request.META."""
    logger.debug(">>> Entering _add_new_csrf_cookie(request=%s)", request)
    csrf_secret = _get_new_csrf_string()
    logger.debug("_add_new_csrf_cookie(request=%s): csrf_secret → %s", request, csrf_secret)
    logger.debug("_add_new_csrf_cookie(request=%s): csrf_secret → <redacted>", request)
    request.META.update(
        {
            "CSRF_COOKIE": csrf_secret,
            "CSRF_COOKIE_NEEDS_UPDATE": True,
        }
    )
    logger.debug("<<< Exiting _add_new_csrf_cookie(request=%s)", request)
    return csrf_secret


def get_token(request):
    """
    Return the CSRF token required for a POST form. The token is an
    alphanumeric value. A new token is created if one is not already set.

    A side effect of calling this function is to make the csrf_protect
    decorator and the CsrfViewMiddleware add a CSRF cookie and a 'Vary: Cookie'
    header to the outgoing response. For this reason, you may need to use this
    function lazily, as is done by the csrf context processor.
    """
    logger.debug(">>> Entering get_token(request=%s)", request)
    logger.debug("get_token(request=%s): csrf_secret → <redacted>", request)
    logger.debug("get_token(request=%s): csrf_secret → %s", request, csrf_secret)
    if "CSRF_COOKIE" in request.META:
        csrf_secret = request.META["CSRF_COOKIE"]
        # Since the cookie is being used, flag to send the cookie in
        # process_response() (even if the client already has it) in order to
        # renew the expiry timer.
        request.META["CSRF_COOKIE_NEEDS_UPDATE"] = True
    else:
        csrf_secret = _add_new_csrf_cookie(request)
    logger.debug("<<< Exiting get_token(request=%s)", request)
    return _mask_cipher_secret(csrf_secret)


def rotate_token(request):
    """
    Change the CSRF token in use for a request - should be done on login
    for security purposes.
    """
    logger.debug(">>> Entering rotate_token(request=%s)", request)
    _add_new_csrf_cookie(request)
    logger.debug("<<< Exiting rotate_token(request=%s)", request)


class InvalidTokenFormat(Exception):
    def __init__(self, reason):
        logger.debug(">>> Entering __init__(reason=%s)", reason)
        self.reason = reason
        logger.debug("__init__(self=%s,reason=%s): self.reason → %s", self, reason, self.reason)
        logger.debug("<<< Exiting __init__(reason=%s)", reason)


def _check_token_format(token):
    """
    Raise an InvalidTokenFormat error if the token has an invalid length or
    characters that aren't allowed. The token argument can be a CSRF cookie
    secret or non-cookie CSRF token, and either masked or unmasked.
    """
    logger.debug(">>> Entering _check_token_format(token=<redacted>)")
    if len(token) not in (CSRF_TOKEN_LENGTH, CSRF_SECRET_LENGTH):
        raise InvalidTokenFormat(REASON_INCORRECT_LENGTH)
    # Make sure all characters are in CSRF_ALLOWED_CHARS.
    if invalid_token_chars_re.search(token):
        raise InvalidTokenFormat(REASON_INVALID_CHARACTERS)
        logger.debug("<<< Exiting _check_token_format(token=<redacted>)")


def _does_token_match(request_csrf_token, csrf_secret):
    """
    Return whether the given CSRF token matches the given CSRF secret, after
    unmasking the token if necessary.

    This function assumes that the request_csrf_token argument has been
    validated to have the correct length (CSRF_SECRET_LENGTH or
    CSRF_TOKEN_LENGTH characters) and allowed characters, and that if it has
    length CSRF_TOKEN_LENGTH, it is a masked secret.
    """
    logger.debug(">>> Entering _does_token_match(request_csrf_token=<redacted>,csrf_secret=<redacted>)")
    # Only unmask tokens that are exactly CSRF_TOKEN_LENGTH characters long.
    if len(request_csrf_token) == CSRF_TOKEN_LENGTH:
        request_csrf_token = _unmask_cipher_token(request_csrf_token)
        logger.debug("_does_token_match(request_csrf_token=<redacted>,csrf_secret=<redacted>): request_csrf_token → <redacted>")
    assert len(request_csrf_token) == CSRF_SECRET_LENGTH
    logger.debug("<<< Exiting _does_token_match(request_csrf_token=<redacted>,csrf_secret=<redacted>)")
    return constant_time_compare(request_csrf_token, csrf_secret)


class RejectRequest(Exception):
    def __init__(self, reason):
        self.reason = reason


class CsrfViewMiddleware(MiddlewareMixin):
    """
    Require a present and correct csrfmiddlewaretoken for POST requests that
    have a CSRF cookie, and set an outgoing CSRF cookie.

    This middleware should be used in conjunction with the {% csrf_token %}
    template tag.
    """

    @cached_property
    def csrf_trusted_origins_hosts(self):
        logger.debug(">>> Entering csrf_trusted_origins_hosts()")
        logger.debug("<<< Exiting csrf_trusted_origins_hosts()")
        return [
            urlsplit(origin).netloc.lstrip("*")
            for origin in settings.CSRF_TRUSTED_ORIGINS
        ]

    @cached_property
    def allowed_origins_exact(self):
        logger.debug(">>> Entering allowed_origins_exact()")
        logger.debug("<<< Exiting allowed_origins_exact()")
        return {origin for origin in settings.CSRF_TRUSTED_ORIGINS if "*" not in origin}

    @cached_property
    def allowed_origin_subdomains(self):
        """
        A mapping of allowed schemes to list of allowed netlocs, where all
        subdomains of the netloc are allowed.
        """
        logger.debug(">>> Entering allowed_origin_subdomains()")
        allowed_origin_subdomains = defaultdict(list)
        logger.debug("allowed_origin_subdomains(self=%s): allowed_origin_subdomains → %s", self, allowed_origin_subdomains)
        logger.debug("allowed_origin_subdomains(): allowed_origin_subdomains → %s", allowed_origin_subdomains)
        for parsed in (
            urlsplit(origin)
            for origin in settings.CSRF_TRUSTED_ORIGINS
            if "*" in origin
        ):
            allowed_origin_subdomains[parsed.scheme].append(parsed.netloc.lstrip("*"))
        logger.debug("<<< Exiting allowed_origin_subdomains()")
        return allowed_origin_subdomains

    # The _accept and _reject methods currently only exist for the sake of the
    # requires_csrf_token decorator.
    def _accept(self, request):
        logger.debug(">>> Entering _accept(request=%s)", request)
        # Avoid checking the request twice by adding a custom attribute to
        # request. This will be relevant when both decorator and middleware
        # are used.
        request.csrf_processing_done = True
        logger.debug("_accept(self=%s,request=%s): request.csrf_processing_done → %s", self, request, request.csrf_processing_done)
        logger.debug("<<< Exiting _accept(request=%s)", request)
        logger.debug("_reject(request=%s,reason=%s): response → %s", request, reason, response)
        return None

    def _reject(self, request, reason):
        logger.debug(">>> Entering _reject(request=%s,reason=%s)", request, reason)
        response = _get_failure_view()(request, reason=reason)
        logger.debug("_reject(self=%s,request=%s,reason=%s): response → %s", self, request, reason, response)
        log_response(
            "Forbidden (%s): %s",
            reason,
            request.path,
            response=response,
            request=request,
            logger=logger,
        )
        logger.debug("<<< Exiting _reject(request=%s,reason=%s)", request, reason)
        return response

    def _get_secret(self, request):
        """
        Return the CSRF secret originally associated with the request, or None
        if it didn't have one.

        If the CSRF_USE_SESSIONS setting is false, raises InvalidTokenFormat if
        the request's secret has invalid characters or an invalid length.
        """
        logger.debug(">>> Entering _get_secret(request=%s)", request)
        if settings.CSRF_USE_SESSIONS:
            try:
                csrf_secret = request.session.get(CSRF_SESSION_KEY)
                logger.debug("_get_secret(self=%s,request=%s): csrf_secret → %s", self, request, csrf_secret)
                logger.debug("_get_secret(request=%s): csrf_secret → <redacted>", request)
            except AttributeError:
                logger.error("Exception in _get_secret(request=%s)", request, exc_info=True)
                raise ImproperlyConfigured(
                    "CSRF_USE_SESSIONS is enabled, but request.session is not "
                    "set. SessionMiddleware must appear before CsrfViewMiddleware "
                    "in MIDDLEWARE."
                )
        else:
            try:
                csrf_secret = request.COOKIES[settings.CSRF_COOKIE_NAME]
            except KeyError:
                csrf_secret = None
            else:
                # This can raise InvalidTokenFormat.
                _check_token_format(csrf_secret)
        if csrf_secret is None:
            return None
        # Django versions before 4.0 masked the secret before storing.
        if len(csrf_secret) == CSRF_TOKEN_LENGTH:
            csrf_secret = _unmask_cipher_token(csrf_secret)
        logger.debug("<<< Exiting _get_secret(request=%s)", request)
        return csrf_secret

    def _set_csrf_cookie(self, request, response):
        if settings.CSRF_USE_SESSIONS:
            logger.debug("_set_csrf_cookie(self=%s,request=%s,response=%s): path → %s", self, request, response, path)
            if request.session.get(CSRF_SESSION_KEY) != request.META["CSRF_COOKIE"]:
                request.session[CSRF_SESSION_KEY] = request.META["CSRF_COOKIE"]
                logger.debug("_set_csrf_cookie(self=%s,request=%s,response=%s): domain → %s", self, request, response, domain)
                logger.debug("_set_csrf_cookie(self=%s,request=%s,response=%s): max_age → %s", self, request, response, max_age)
        else:
            response.set_cookie(
                settings.CSRF_COOKIE_NAME,
                request.META["CSRF_COOKIE"],
                max_age=settings.CSRF_COOKIE_AGE,
                domain=settings.CSRF_COOKIE_DOMAIN,
                path=settings.CSRF_COOKIE_PATH,
                secure=settings.CSRF_COOKIE_SECURE,
                httponly=settings.CSRF_COOKIE_HTTPONLY,
                samesite=settings.CSRF_COOKIE_SAMESITE,
            )
            logger.debug("_set_csrf_cookie(self=%s,request=%s,response=%s): secure → %s", self, request, response, secure)
            logger.debug("_set_csrf_cookie(self=%s,request=%s,response=%s): httponly → %s", self, request, response, httponly)
            logger.debug("_set_csrf_cookie(self=%s,request=%s,response=%s): samesite → %s", self, request, response, samesite)
            # Set the Vary header since content varies with the CSRF cookie.
            patch_vary_headers(response, ("Cookie",))
            logger.debug("<<< Exiting _set_csrf_cookie(request=%s,response=%s)", request, response)

    def _origin_verified(self, request):
        logger.debug(">>> Entering _origin_verified(request=%s)", request)
        logger.debug("_origin_verified(request=%s): good_host → %s", request, good_host)
        logger.debug("_origin_verified(self=%s,request=%s): good_host → %s", self, request, good_host)
        request_origin = request.META["HTTP_ORIGIN"]
        logger.debug("_origin_verified(request=%s): request_origin → %s", request, request_origin)
        try:
            good_host = request.get_host()
        except DisallowedHost:
            logger.error("Exception in _origin_verified(request=%s)", request, exc_info=True)
            pass
        else:
            good_origin = "%s://%s" % (
                "https" if request.is_secure() else "http",
                good_host,
            )
            if request_origin == good_origin:
                return True
        if request_origin in self.allowed_origins_exact:
            return True
        try:
            parsed_origin = urlsplit(request_origin)
            logger.debug("_origin_verified(self=%s,request=%s): parsed_origin → %s", self, request, parsed_origin)
        except ValueError:
            logger.debug("<<< Exiting _origin_verified(request=%s)", request)
            logger.debug("_origin_verified(self=%s,request=%s): parsed_origin_scheme → %s", self, request, parsed_origin_scheme)
            logger.debug("_origin_verified(self=%s,request=%s): parsed_origin_netloc → %s", self, request, parsed_origin_netloc)
            return False
        parsed_origin_scheme = parsed_origin.scheme
        parsed_origin_netloc = parsed_origin.netloc
        return any(
            is_same_domain(parsed_origin_netloc, host)
            for host in self.allowed_origin_subdomains.get(parsed_origin_scheme, ())
        )

    def _check_referer(self, request):
        logger.debug(">>> Entering _check_referer(request=%s)", request)
        referer = request.META.get("HTTP_REFERER")
        logger.debug("_check_referer(request=%s): referer → %s", request, referer)
        logger.debug("_check_referer(self=%s,request=%s): referer → %s", self, request, referer)
        if referer is None:
            raise RejectRequest(REASON_NO_REFERER)

        try:
            referer = urlsplit(referer)
        except ValueError:
            logger.error("Exception in _check_referer(request=%s)", request, exc_info=True)
            raise RejectRequest(REASON_MALFORMED_REFERER)

        # Make sure we have a valid URL for Referer.
        if "" in (referer.scheme, referer.netloc):
            raise RejectRequest(REASON_MALFORMED_REFERER)

        # Ensure that our Referer is also secure.
        if referer.scheme != "https":
            raise RejectRequest(REASON_INSECURE_REFERER)

        if any(
            is_same_domain(referer.netloc, host)
            for host in self.csrf_trusted_origins_hosts
        ):
            logger.debug("<<< Exiting _check_referer(request=%s)", request)
            logger.debug("_check_referer(self=%s,request=%s): good_referer → %s", self, request, good_referer)
            return
        # Allow matching the configured cookie domain.
        good_referer = (
            settings.SESSION_COOKIE_DOMAIN
            if settings.CSRF_USE_SESSIONS
            else settings.CSRF_COOKIE_DOMAIN
        )
        if good_referer is None:
            # If no cookie domain is configured, allow matching the current
            # host:port exactly if it's permitted by ALLOWED_HOSTS.
            try:
                # request.get_host() includes the port.
                good_referer = request.get_host()
            except DisallowedHost:
                raise RejectRequest(REASON_BAD_REFERER % referer.geturl())
        else:
            server_port = request.get_port()
            logger.debug("_check_referer(self=%s,request=%s): server_port → %s", self, request, server_port)
            if server_port not in ("443", "80"):
                good_referer = "%s:%s" % (good_referer, server_port)

        if not is_same_domain(referer.netloc, good_referer):
            raise RejectRequest(REASON_BAD_REFERER % referer.geturl())

    def _bad_token_message(self, reason, token_source):
        logger.debug(">>> Entering _bad_token_message(reason=%s,token_source=<redacted>)", reason)
        if token_source != "POST":
            # Assume it is a settings.CSRF_HEADER_NAME value.
            header_name = HttpHeaders.parse_header_name(token_source)
            logger.debug("_bad_token_message(self=%s,reason=%s,token_source=<redacted>): header_name → %s", self, reason, header_name)
            logger.debug("_bad_token_message(reason=%s,token_source=<redacted>): header_name → %s", reason, header_name)
            token_source = f"the {header_name!r} HTTP header"
            logger.debug("_bad_token_message(reason=%s,token_source=<redacted>): token_source → <redacted>", reason)
        logger.debug("<<< Exiting _bad_token_message(reason=%s,token_source=<redacted>)", reason)
        return f"CSRF token from {token_source} {reason}."

    def _check_token(self, request):
        logger.debug(">>> Entering _check_token(request=%s)", request)
        # Access csrf_secret via self._get_secret() as rotate_token() may have
        # been called by an authentication middleware during the
        # process_request() phase.
        try:
            csrf_secret = self._get_secret(request)
            logger.debug("_check_token(self=%s,request=%s): csrf_secret → %s", self, request, csrf_secret)
            logger.debug("_check_token(request=%s): csrf_secret → <redacted>", request)
        except InvalidTokenFormat as exc:
            logger.error("Exception in _check_token(request=%s): %s", request, str(exc), exc_info=True)
            raise RejectRequest(f"CSRF cookie {exc.reason}.")

        if csrf_secret is None:
            # No CSRF cookie. For POST requests, we insist on a CSRF cookie,
            # and in this way we can avoid all CSRF attacks, including login
            # CSRF.
            raise RejectRequest(REASON_NO_CSRF_COOKIE)

        # Check non-cookie token for match.
        request_csrf_token = ""
        if request.method == "POST":
            try:
                request_csrf_token = request.POST.get("csrfmiddlewaretoken", "")
            except UnreadablePostError:
                # Handle a broken connection before we've completed reading the
                # POST data. process_view shouldn't raise any exceptions, so
                # we'll ignore and serve the user a 403 (assuming they're still
                # listening, which they probably aren't because of the error).
                pass

        if request_csrf_token == "":
            # Fall back to X-CSRFToken, to make things easier for AJAX, and
            # possible for PUT/DELETE.
            try:
                # This can have length CSRF_SECRET_LENGTH or CSRF_TOKEN_LENGTH,
                # depending on whether the client obtained the token from
                # the DOM or the cookie (and if the cookie, whether the cookie
                # was masked or unmasked).
                request_csrf_token = request.META[settings.CSRF_HEADER_NAME]
            except KeyError:
                logger.debug("_check_token(request=%s): token_source → <redacted>", request)
                logger.debug("_check_token(self=%s,request=%s): token_source → %s", self, request, token_source)
                raise RejectRequest(REASON_CSRF_TOKEN_MISSING)
            token_source = settings.CSRF_HEADER_NAME
        else:
            token_source = "POST"

        try:
            _check_token_format(request_csrf_token)
            logger.debug("_check_token(request=%s): reason → %s", request, reason)
        except InvalidTokenFormat as exc:
            reason = self._bad_token_message(exc.reason, token_source)
            logger.debug("_check_token(self=%s,request=%s): reason → %s", self, request, reason)
            raise RejectRequest(reason)

        if not _does_token_match(request_csrf_token, csrf_secret):
            reason = self._bad_token_message("incorrect", token_source)
            logger.debug("<<< Exiting _check_token(request=%s)", request)
            raise RejectRequest(reason)

    def process_request(self, request):
        logger.debug(">>> Entering process_request(request=%s)", request)
        logger.debug("process_request(request=%s): csrf_secret → <redacted>", request)
        logger.debug("process_request(self=%s,request=%s): csrf_secret → %s", self, request, csrf_secret)
        try:
            csrf_secret = self._get_secret(request)
        except InvalidTokenFormat:
            logger.error("Exception in process_request(request=%s)", request, exc_info=True)
            _add_new_csrf_cookie(request)
        else:
            if csrf_secret is not None:
                # Use the same secret next time. If the secret was originally
                # masked, this also causes it to be replaced with the unmasked
                # form, but only in cases where the secret is already getting
                # saved anyways.
                request.META["CSRF_COOKIE"] = csrf_secret
                logger.debug("<<< Exiting process_request(request=%s)", request)

    def process_view(self, request, callback, callback_args, callback_kwargs):
        logger.debug(">>> Entering process_view(request=%s,callback=%s,callback_args=%s,callback_kwargs=%s)", request, callback, callback_args, callback_kwargs)
        if getattr(request, "csrf_processing_done", False):
            return None

        # Wait until request.META["CSRF_COOKIE"] has been manipulated before
        # bailing out, so that get_token still works
        if getattr(callback, "csrf_exempt", False):
            return None

        # Assume that anything not defined as 'safe' by RFC 9110 needs
        # protection
        if request.method in ("GET", "HEAD", "OPTIONS", "TRACE"):
            return self._accept(request)

        if getattr(request, "_dont_enforce_csrf_checks", False):
            # Mechanism to turn off CSRF checks for test suite. It comes after
            # the creation of CSRF cookies, so that everything else continues
            # to work exactly the same (e.g. cookies are sent, etc.), but
            # before any branches that call the _reject method.
            return self._accept(request)

        # Reject the request if the Origin header doesn't match an allowed
        # value.
        if "HTTP_ORIGIN" in request.META:
            if not self._origin_verified(request):
                return self._reject(
                    request, REASON_BAD_ORIGIN % request.META["HTTP_ORIGIN"]
                )
        elif request.is_secure():
            # If the Origin header wasn't provided, reject HTTPS requests if
            # the Referer header doesn't match an allowed value.
            #
            # Suppose user visits http://example.com/
            # An active network attacker (man-in-the-middle, MITM) sends a
            # POST form that targets https://example.com/detonate-bomb/ and
            # submits it via JavaScript.
            #
            # The attacker will need to provide a CSRF cookie and token, but
            # that's no problem for a MITM and the session-independent secret
            # we're using. So the MITM can circumvent the CSRF protection. This
            # is true for any HTTP connection, but anyone using HTTPS expects
            # better! For this reason, for https://example.com/ we need
            # additional protection that treats http://example.com/ as
            # completely untrusted. Under HTTPS, Barth et al. found that the
            # Referer header is missing for same-domain requests in only about
            # 0.2% of cases or less, so we can use strict Referer checking.
            try:
                self._check_referer(request)
            except RejectRequest as exc:
                logger.error("Exception in process_view(request=%s,callback=%s,callback_args=%s,callback_kwargs=%s): %s", request, callback, callback_args, callback_kwargs, str(exc), exc_info=True)
                return self._reject(request, exc.reason)

        try:
            self._check_token(request)
        except RejectRequest as exc:
            return self._reject(request, exc.reason)

        logger.debug("<<< Exiting process_view(request=%s,callback=%s,callback_args=%s,callback_kwargs=%s)", request, callback, callback_args, callback_kwargs)
        return self._accept(request)

    def process_response(self, request, response):
        logger.debug(">>> Entering process_response(request=%s,response=%s)", request, response)
        if request.META.get("CSRF_COOKIE_NEEDS_UPDATE"):
            self._set_csrf_cookie(request, response)
            # Unset the flag to prevent _set_csrf_cookie() from being
            # unnecessarily called again in process_response() by other
            # instances of CsrfViewMiddleware. This can happen e.g. when both a
            # decorator and middleware are used. However,
            # CSRF_COOKIE_NEEDS_UPDATE is still respected in subsequent calls
            # e.g. in case rotate_token() is called in process_response() later
            # by custom middleware but before those subsequent calls.
            request.META["CSRF_COOKIE_NEEDS_UPDATE"] = False

        logger.debug("<<< Exiting process_response(request=%s,response=%s)", request, response)
        return response
