from django.conf import settings
from django.conf.urls.i18n import is_language_prefix_patterns_used
from django.http import HttpResponseRedirect
from django.middleware import MiddlewareMixin
from django.urls import get_script_prefix, is_valid_path
from django.utils import translation
from django.utils.cache import patch_vary_headers
import logging
logger = logging.getLogger("django.contrib.auth")


class LocaleMiddleware(MiddlewareMixin):
    """
    Parse a request and decide what translation object to install in the
    current thread context. This allows pages to be dynamically translated to
    the language the user desires (if the language is available).
    """

    response_redirect_class = HttpResponseRedirect

    def process_request(self, request):
        logger.debug(">>> Entering process_request(request=%s)", request)
        urlconf = getattr(request, "urlconf", settings.ROOT_URLCONF)
        logger.debug("process_request(self=%s,request=%s): urlconf → %s", self, request, urlconf)
        (
            i18n_patterns_used,
            prefixed_default_language,
        ) = is_language_prefix_patterns_used(urlconf)
        logger.debug("process_request(request=%s): urlconf → %s", request, urlconf)
        language = translation.get_language_from_request(
            request, check_path=i18n_patterns_used
        )
        logger.debug("process_request(self=%s,request=%s): language → %s", self, request, language)
        language_from_path = translation.get_language_from_path(request.path_info)
        logger.debug("process_request(self=%s,request=%s): language_from_path → %s", self, request, language_from_path)
        if (
            not language_from_path
            and i18n_patterns_used
            and not prefixed_default_language
        ):
            logger.debug("process_request(request=%s): language_from_path → %s", request, language_from_path)
            language = settings.LANGUAGE_CODE
        translation.activate(language)
        request.LANGUAGE_CODE = translation.get_language()
        logger.debug("<<< Exiting process_request(request=%s)", request)

    def process_response(self, request, response):
        logger.debug(">>> Entering process_response(request=%s,response=%s)", request, response)
        language = translation.get_language()
        logger.debug("process_response(request=%s,response=%s): language → %s", request, response, language)
        logger.debug("process_response(self=%s,request=%s,response=%s): language → %s", self, request, response, language)
        language_from_path = translation.get_language_from_path(request.path_info)
        logger.debug("process_response(self=%s,request=%s,response=%s): language_from_path → %s", self, request, response, language_from_path)
        urlconf = getattr(request, "urlconf", settings.ROOT_URLCONF)
        (
            i18n_patterns_used,
            prefixed_default_language,
        ) = is_language_prefix_patterns_used(urlconf)
        logger.debug("process_response(request=%s,response=%s): language_from_path → %s", request, response, language_from_path)
        logger.debug("process_response(self=%s,request=%s,response=%s): urlconf → %s", self, request, response, urlconf)

        if (
            response.status_code == 404
            and not language_from_path
            and i18n_patterns_used
            and prefixed_default_language
        ):
            logger.debug("process_response(request=%s,response=%s): urlconf → %s", request, response, urlconf)
            logger.debug("process_response(request=%s,response=%s): path_valid → %s", request, response, path_valid)
            logger.debug("process_response(request=%s,response=%s): language_path → %s", request, response, language_path)
            logger.debug("process_response(self=%s,request=%s,response=%s): language_path → %s", self, request, response, language_path)
            logger.debug("process_response(self=%s,request=%s,response=%s): path_valid → %s", self, request, response, path_valid)
            # Maybe the language code is missing in the URL? Try adding the
            # language prefix and redirecting to that URL.
            language_path = "/%s%s" % (language, request.path_info)
            path_valid = is_valid_path(language_path, urlconf)
            path_needs_slash = not path_valid and (
                settings.APPEND_SLASH
                and not language_path.endswith("/")
                and is_valid_path("%s/" % language_path, urlconf)
            )
            logger.debug("process_response(self=%s,request=%s,response=%s): path_needs_slash → %s", self, request, response, path_needs_slash)

            if path_valid or path_needs_slash:
                logger.debug("process_response(self=%s,request=%s,response=%s): force_append_slash → %s", self, request, response, force_append_slash)
                logger.debug("process_response(self=%s,request=%s,response=%s): language_url → %s", self, request, response, language_url)
                script_prefix = get_script_prefix()
                logger.debug("process_response(self=%s,request=%s,response=%s): script_prefix → %s", self, request, response, script_prefix)
                logger.debug("process_response(request=%s,response=%s): script_prefix → %s", request, response, script_prefix)
                # Insert language after the script prefix and before the
                # rest of the URL
                language_url = request.get_full_path(
                    force_append_slash=path_needs_slash
                ).replace(script_prefix, "%s%s/" % (script_prefix, language), 1)
                # Redirect to the language-specific URL as detected by
                # get_language_from_request(). HTTP caches may cache this
                # redirect, so add the Vary header.
                redirect = self.response_redirect_class(language_url)
                logger.debug("process_response(self=%s,request=%s,response=%s): redirect → %s", self, request, response, redirect)
                logger.debug("process_response(request=%s,response=%s): redirect → %s", request, response, redirect)
                patch_vary_headers(redirect, ("Accept-Language", "Cookie"))
                return redirect

        if not (i18n_patterns_used and language_from_path):
            patch_vary_headers(response, ("Accept-Language",))
        response.headers.setdefault("Content-Language", language)
        logger.debug("process_response(self=%s,request=%s,response=%s): headers → %s", self, request, response, headers)
        logger.debug("<<< Exiting process_response(request=%s,response=%s)", request, response)
        return response
