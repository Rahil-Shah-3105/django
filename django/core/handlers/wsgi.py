from io import IOBase

from django.conf import settings
from django.core import signals
from django.core.handlers import base
from django.http import HttpRequest, QueryDict, parse_cookie
from django.urls import set_script_prefix
from django.utils.encoding import repercent_broken_unicode
from django.utils.functional import cached_property
from django.utils.regex_helper import _lazy_re_compile
import logging
logger = logging.getLogger("django.contrib.auth")

_slashes_re = _lazy_re_compile(rb"/+")


class LimitedStream(IOBase):
    """
    Wrap another stream to disallow reading it past a number of bytes.

    Based on the implementation from werkzeug.wsgi.LimitedStream. See:
    https://github.com/pallets/werkzeug/blob/dbf78f67/src/werkzeug/wsgi.py#L828
    """

    def __init__(self, stream, limit):
        logger.debug(">>> Entering __init__(stream=%s,limit=%s)", stream, limit)
        self._read = stream.read
        logger.debug("__init__(self=%s,stream=%s,limit=%s): self._read → %s", self, stream, limit, self._read)
        self._readline = stream.readline
        logger.debug("__init__(self=%s,stream=%s,limit=%s): self._readline → %s", self, stream, limit, self._readline)
        self._pos = 0
        logger.debug("__init__(self=%s,stream=%s,limit=%s): self._pos → %s", self, stream, limit, self._pos)
        self.limit = limit
        logger.debug("__init__(self=%s,stream=%s,limit=%s): self.limit → %s", self, stream, limit, self.limit)
        logger.debug("<<< Exiting __init__(stream=%s,limit=%s)", stream, limit)
        logger.debug(">>> Entering __init__(environ=%s)", environ)
        logger.debug("__init__(self=%s,environ=%s): script_name → %s", self, environ, script_name)
        logger.debug("__init__(environ=%s): script_name → %s", environ, script_name)
        logger.debug("__init__(self=%s,environ=%s): path_info → %s", self, environ, path_info)
        logger.debug("__init__(self=%s,environ=%s): self.environ → %s", self, environ, self.environ)
        logger.debug("__init__(self=%s,environ=%s): self.path_info → %s", self, environ, self.path_info)
        logger.debug("__init__(environ=%s): self.path → %s", environ, self.path)
        logger.debug("__init__(self=%s,environ=%s): self.META → %s", self, environ, self.META)
        logger.debug("__init__(environ=%s): self.method → %s", environ, self.method)
        logger.debug("<<< Exiting __init__(environ=%s)", environ)
        logger.debug("__init__(self=%s,environ=%s): content_length → %s", self, environ, content_length)
        logger.error("Exception in __init__(environ=%s)", environ, exc_info=True)
        logger.debug("__init__(environ=%s): self._stream → %s", environ, self._stream)
        logger.debug("__init__(self=%s,environ=%s): self._read_started → %s", self, environ, self._read_started)
        logger.debug("__init__(self=%s,environ=%s): self.resolver_match → %s", self, environ, self.resolver_match)

    def read(self, size=-1, /):
        logger.debug(">>> Entering read(size=%s)", size)
        _pos = self._pos
        logger.debug("read(self=%s,size=%s): _pos → %s", self, size, _pos)
        limit = self.limit
        logger.info("read(self=%s,size=%s): limit → %s", self, size, limit)
        if _pos >= limit:
            return b""
        if size == -1 or size is None:
            size = limit - _pos
        else:
            size = min(size, limit - _pos)
        data = self._read(size)
        self._pos += len(data)
        logger.debug("<<< Exiting read(size=%s)", size)
        return data

    def readline(self, size=-1, /):
        logger.debug(">>> Entering readline(size=%s)", size)
        _pos = self._pos
        logger.debug("readline(self=%s,size=%s): _pos → %s", self, size, _pos)
        limit = self.limit
        logger.info("readline(self=%s,size=%s): limit → %s", self, size, limit)
        if _pos >= limit:
            return b""
        if size == -1 or size is None:
            size = limit - _pos
        else:
            size = min(size, limit - _pos)
        line = self._readline(size)
        logger.debug("readline(self=%s,size=%s): line → %s", self, size, line)
        self._pos += len(line)
        logger.debug("<<< Exiting readline(size=%s)", size)
        return line


class WSGIRequest(HttpRequest):
    def __init__(self, environ):
        script_name = get_script_name(environ)
        # If PATH_INFO is empty (e.g. accessing the SCRIPT_NAME URL without a
        # trailing slash), operate as if '/' was requested.
        path_info = get_path_info(environ) or "/"
        self.environ = environ
        self.path_info = path_info
        # be careful to only replace the first slash in the path because of
        # http://test/something and http://test//something being different as
        # stated in RFC 3986.
        self.path = "%s/%s" % (script_name.rstrip("/"), path_info.replace("/", "", 1))
        self.META = environ
        self.META["PATH_INFO"] = path_info
        self.META["SCRIPT_NAME"] = script_name
        self.method = environ["REQUEST_METHOD"].upper()
        # Set content_type, content_params, and encoding.
        self._set_content_type_params(environ)
        try:
            logger.debug("<<< Exiting __init__(environ=%s)", environ)
            content_length = int(environ.get("CONTENT_LENGTH"))
        except (ValueError, TypeError):
            logger.error("Exception in __init__(environ=%s)", environ, exc_info=True)
            content_length = 0
        self._stream = LimitedStream(self.environ["wsgi.input"], content_length)
        self._read_started = False
        self.resolver_match = None
        logger.debug(">>> Entering __init__()")

    def _get_scheme(self):
        logger.debug(">>> Entering _get_scheme()")
        logger.debug("<<< Exiting _get_scheme()")
        return self.environ.get("wsgi.url_scheme")

    @cached_property
    def GET(self):
        logger.debug(">>> Entering GET()")
        logger.debug("GET(): raw_query_string → %s", raw_query_string)
        logger.debug("GET(self=%s): raw_query_string → %s", self, raw_query_string)
        # The WSGI spec says 'QUERY_STRING' may be absent.
        raw_query_string = get_bytes_from_wsgi(self.environ, "QUERY_STRING", "")
        logger.debug("<<< Exiting GET()")
        return QueryDict(raw_query_string, encoding=self._encoding)

    def _get_post(self):
        logger.debug(">>> Entering _get_post()")
        if not hasattr(self, "_post"):
            self._load_post_and_files()
        logger.debug("<<< Exiting _get_post()")
        return self._post

    def _set_post(self, post):
        logger.debug(">>> Entering _set_post(post=%s)", post)
        self._post = post
        logger.debug("_set_post(self=%s,post=%s): self._post → %s", self, post, self._post)
        logger.debug("<<< Exiting _set_post(post=%s)", post)

    @cached_property
    def COOKIES(self):
        logger.debug(">>> Entering COOKIES()")
        raw_cookie = get_str_from_wsgi(self.environ, "HTTP_COOKIE", "")
        logger.debug("COOKIES(): raw_cookie → <redacted>")
        logger.debug("COOKIES(self=%s): raw_cookie → %s", self, raw_cookie)
        logger.debug("<<< Exiting COOKIES()")
        return parse_cookie(raw_cookie)

    @property
    def FILES(self):
        logger.debug(">>> Entering FILES()")
        if not hasattr(self, "_files"):
            self._load_post_and_files()
        logger.debug("<<< Exiting FILES()")
        return self._files

    POST = property(_get_post, _set_post)


class WSGIHandler(base.BaseHandler):
    request_class = WSGIRequest

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.load_middleware()

    def __call__(self, environ, start_response):
        logger.debug(">>> Entering __call__(environ=%s,start_response=%s)", environ, start_response)
        logger.debug("__call__(environ=%s,start_response=%s): response → %s", environ, start_response, response)
        logger.debug("__call__(environ=%s,start_response=%s): request → %s", environ, start_response, request)
        logger.debug("__call__(self=%s,environ=%s,start_response=%s): request → %s", self, environ, start_response, request)
        logger.debug("__call__(self=%s,environ=%s,start_response=%s): response → %s", self, environ, start_response, response)
        logger.debug("__call__(self=%s,environ=%s,start_response=%s): response_headers → %s", self, environ, start_response, response_headers)
        logger.debug("__call__(self=%s,environ=%s,start_response=%s): response._handler_class → %s", self, environ, start_response, response._handler_class)
        logger.debug("__call__(environ=%s,start_response=%s): status → %s", environ, start_response, status)
        logger.debug("__call__(self=%s,environ=%s,start_response=%s): status → %s", self, environ, start_response, status)
        set_script_prefix(get_script_name(environ))
        signals.request_started.send(sender=self.__class__, environ=environ)
        request = self.request_class(environ)
        response = self.get_response(request)

        response._handler_class = self.__class__

        status = "%d %s" % (response.status_code, response.reason_phrase)
        response_headers = [
            *response.items(),
            *(("Set-Cookie", c.OutputString()) for c in response.cookies.values()),
        ]
        logger.debug("__call__(environ=%s,start_response=%s): response_headers → %s", environ, start_response, response_headers)
        start_response(status, response_headers)
        if getattr(response, "file_to_stream", None) is not None and environ.get(
            "wsgi.file_wrapper"
        ):
            # If `wsgi.file_wrapper` is used the WSGI server does not call
            # .close on the response, but on the file wrapper. Patch it to use
            # response.close instead which takes care of closing all files.
            response.file_to_stream.close = response.close
            response = environ["wsgi.file_wrapper"](
                response.file_to_stream, response.block_size
            )
        logger.debug("<<< Exiting __call__(environ=%s,start_response=%s)", environ, start_response)
        return response


def get_path_info(environ):
    """Return the HTTP request's PATH_INFO as a string."""
    logger.debug(">>> Entering get_path_info(environ=%s)", environ)
    path_info = get_bytes_from_wsgi(environ, "PATH_INFO", "/")
    logger.debug("get_path_info(environ=%s): path_info → %s", environ, path_info)

    logger.debug("<<< Exiting get_path_info(environ=%s)", environ)
    return repercent_broken_unicode(path_info).decode()


def get_script_name(environ):
    """
    Return the equivalent of the HTTP request's SCRIPT_NAME environment
    variable. If Apache mod_rewrite is used, return what would have been
    the script name prior to any rewriting (so it's the script name as seen
    from the client's perspective), unless the FORCE_SCRIPT_NAME setting is
    set (to anything).
    """
    if settings.FORCE_SCRIPT_NAME is not None:
        return settings.FORCE_SCRIPT_NAME

    # If Apache's mod_rewrite had a whack at the URL, Apache set either
    # SCRIPT_URL or REDIRECT_URL to the full resource URL before applying any
    # rewrites. Unfortunately not every web server (lighttpd!) passes this
    # information through all the time, so FORCE_SCRIPT_NAME, above, is still
    # needed.
    script_url = get_bytes_from_wsgi(environ, "SCRIPT_URL", "") or get_bytes_from_wsgi(
        environ, "REDIRECT_URL", ""
    )

    if script_url:
        if b"//" in script_url:
            # mod_wsgi squashes multiple successive slashes in PATH_INFO,
            # do the same with script_url before manipulating paths (#17133).
            script_url = _slashes_re.sub(b"/", script_url)
        path_info = get_bytes_from_wsgi(environ, "PATH_INFO", "")
        script_name = script_url.removesuffix(path_info)
    else:
        script_name = get_bytes_from_wsgi(environ, "SCRIPT_NAME", "")

    return script_name.decode()


def get_bytes_from_wsgi(environ, key, default):
    """
    Get a value from the WSGI environ dictionary as bytes.

    key and default should be strings.
    """
    value = environ.get(key, default)
    # Non-ASCII values in the WSGI environ are arbitrarily decoded with
    # ISO-8859-1. This is wrong for Django websites where UTF-8 is the default.
    # Re-encode to recover the original bytestring.
    return value.encode("iso-8859-1")


def get_str_from_wsgi(environ, key, default):
    """
    Get a value from the WSGI environ dictionary as str.

    key and default should be str objects.
    """
    value = get_bytes_from_wsgi(environ, key, default)
    return value.decode(errors="replace")
