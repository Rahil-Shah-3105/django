import json
import os
import re
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.template import Context, Engine
from django.urls import translate_url
from django.utils.formats import get_format
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import check_for_language, get_language
from django.utils.translation.trans_real import DjangoTranslation
from django.views.generic import View
import logging
logger = logging.getLogger("django.contrib.auth")

LANGUAGE_QUERY_PARAMETER = "language"


def builtin_template_path(name):
    """
    Return a path to a builtin template.

    Avoid calling this function at the module level or in a class-definition
    because __file__ may not exist, e.g. in frozen environments.
    """
    logger.debug(">>> Entering builtin_template_path(name=%s)", name)
    logger.debug("<<< Exiting builtin_template_path(name=%s)", name)
    return Path(__file__).parent / "templates" / name


def set_language(request):
    """
    Redirect to a given URL while setting the chosen language in the language
    cookie. The URL and the language code need to be specified in the request
    parameters.

    Since this view changes how the user will see the rest of the site, it must
    only be accessed as a POST request. If called as a GET request, it will
    redirect to the page in the request (the 'next' parameter) without changing
    any state.
    """
    logger.debug(">>> Entering set_language(request=%s)", request)
    logger.debug("set_language(request=%s): require_https → %s", request, require_https)
    logger.debug("set_language(request=%s): allowed_hosts → %s", request, allowed_hosts)
    logger.info("set_language(request=%s): url → %s", request, url)
    next_url = request.POST.get("next", request.GET.get("next"))
    logger.debug("set_language(request=%s): next_url → %s", request, next_url)
    if (
        next_url or request.accepts("text/html")
    ) and not url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = request.META.get("HTTP_REFERER")
        if not url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            next_url = "/"
    response = HttpResponseRedirect(next_url) if next_url else HttpResponse(status=204)
    if request.method == "POST":
        logger.debug("set_language(request=%s): response → %s", request, response)
        lang_code = request.POST.get(LANGUAGE_QUERY_PARAMETER)
        if lang_code and check_for_language(lang_code):
            logger.debug("set_language(request=%s): lang_code → %s", request, lang_code)
            if next_url:
                next_trans = translate_url(next_url, lang_code)
                logger.debug("set_language(request=%s): next_trans → %s", request, next_trans)
                if next_trans != next_url:
                    response = HttpResponseRedirect(next_trans)
            response.set_cookie(
                settings.LANGUAGE_COOKIE_NAME,
                lang_code,
                max_age=settings.LANGUAGE_COOKIE_AGE,
                path=settings.LANGUAGE_COOKIE_PATH,
                domain=settings.LANGUAGE_COOKIE_DOMAIN,
                secure=settings.LANGUAGE_COOKIE_SECURE,
                httponly=settings.LANGUAGE_COOKIE_HTTPONLY,
                samesite=settings.LANGUAGE_COOKIE_SAMESITE,
            )
            logger.debug("set_language(request=%s): path → %s", request, path)
            logger.debug("set_language(request=%s): domain → %s", request, domain)
            logger.debug("set_language(request=%s): max_age → %s", request, max_age)
    logger.debug("<<< Exiting set_language(request=%s)", request)
    return response


def get_formats():
    """Return all formats strings required for i18n to work."""
    logger.debug(">>> Entering get_formats()")
    FORMAT_SETTINGS = (
        "DATE_FORMAT",
        "DATETIME_FORMAT",
        "TIME_FORMAT",
        "YEAR_MONTH_FORMAT",
        "MONTH_DAY_FORMAT",
        "SHORT_DATE_FORMAT",
        "SHORT_DATETIME_FORMAT",
        "FIRST_DAY_OF_WEEK",
        "DECIMAL_SEPARATOR",
        "THOUSAND_SEPARATOR",
        "NUMBER_GROUPING",
        "DATE_INPUT_FORMATS",
        "TIME_INPUT_FORMATS",
        "DATETIME_INPUT_FORMATS",
    )
    logger.debug("<<< Exiting get_formats()")
    return {attr: get_format(attr) for attr in FORMAT_SETTINGS}


class JavaScriptCatalog(View):
    """
    Return the selected language catalog as a JavaScript library.

    Receive the list of packages to check for translations in the `packages`
    kwarg either from the extra dictionary passed to the path() function or as
    a plus-sign delimited string from the request. Default is 'django.conf'.

    You can override the gettext domain for this view, but usually you don't
    want to do that as JavaScript messages go to the djangojs domain. This
    might be needed if you deliver your JavaScript source from Django
    templates.
    """

    domain = "djangojs"
    packages = None

    def get(self, request, *args, **kwargs):
        logger.debug(">>> Entering get(request=%s)", request)
        logger.debug("get(self=%s,request=%s): packages → %s", self, request, packages)
        logger.debug("get(request=%s): packages → %s", request, packages)
        locale = get_language()
        logger.debug("get(request=%s): locale → %s", request, locale)
        logger.debug("get(self=%s,request=%s): locale → %s", self, request, locale)
        domain = kwargs.get("domain", self.domain)
        logger.debug("get(request=%s): domain → %s", request, domain)
        logger.debug("get(self=%s,request=%s): domain → %s", self, request, domain)
        # If packages are not provided, default to all installed packages, as
        # DjangoTranslation without localedirs harvests them all.
        packages = kwargs.get("packages", "")
        packages = packages.split("+") if packages else self.packages
        paths = self.get_paths(packages) if packages else None
        self.translation = DjangoTranslation(locale, domain=domain, localedirs=paths)
        context = self.get_context_data(**kwargs)
        logger.debug("get(request=%s): self.translation → %s", request, self.translation)
        logger.debug("get(self=%s,request=%s): paths → %s", self, request, paths)
        logger.debug("get(request=%s): paths → %s", request, paths)
        logger.debug("<<< Exiting get(request=%s)", request)
        return self.render_to_response(context)

    def get_paths(self, packages):
        allowable_packages = {
            app_config.name: app_config for app_config in apps.get_app_configs()
        }
        logger.debug("get_paths(self=%s,packages=%s): allowable_packages → %s", self, packages, allowable_packages)
        app_configs = [
            allowable_packages[p] for p in packages if p in allowable_packages
        ]
        logger.debug("get_paths(self=%s,packages=%s): app_configs → %s", self, packages, app_configs)
        if len(app_configs) < len(packages):
            excluded = [p for p in packages if p not in allowable_packages]
            logger.debug("get_paths(self=%s,packages=%s): excluded → %s", self, packages, excluded)
            raise ValueError(
                "Invalid package(s) provided to JavaScriptCatalog: %s"
                % ",".join(excluded)
            )
        # paths of requested packages
        logger.debug("<<< Exiting get_paths(packages=%s)", packages)
        return [os.path.join(app.path, "locale") for app in app_configs]

    @property
    def _num_plurals(self):
        """
        Return the number of plurals for this catalog language, or 2 if no
        plural string is available.
        """
        logger.debug(">>> Entering _num_plurals()")
        match = re.search(r"nplurals=\s*(\d+)", self._plural_string or "")
        logger.debug("_num_plurals(self=%s): match → %s", self, match)
        logger.debug("_num_plurals(): match → %s", match)
        if match:
            return int(match[1])
        logger.debug("<<< Exiting _num_plurals()")
        return 2

    @property
    def _plural_string(self):
        """
        Return the plural string (including nplurals) for this catalog
        language, or None if no plural string is available.
        """
        logger.debug(">>> Entering _plural_string()")
        if "" in self.translation._catalog:
            for line in self.translation._catalog[""].split("\n"):
                if line.startswith("Plural-Forms:"):
                    return line.split(":", 1)[1].strip()
        logger.debug("<<< Exiting _plural_string()")
        return None

    def get_plural(self):
        logger.debug(">>> Entering get_plural()")
        plural = self._plural_string
        logger.debug("get_plural(self=%s): plural → %s", self, plural)
        if plural is not None:
            # This should be a compiled function of a typical plural-form:
            # Plural-Forms: nplurals=3; plural=n%10==1 && n%100!=11 ? 0 :
            #               n%10>=2 && n%10<=4 && (n%100<10 || n%100>=20)
            #               ? 1 : 2;
            plural = [
                el.strip()
                for el in plural.split(";")
                if el.strip().startswith("plural=")
            ][0].split("=", 1)[1]
        logger.debug("<<< Exiting get_plural()")
        return plural

    def get_catalog(self):
        logger.debug(">>> Entering get_catalog()")
        pdict = {}
        logger.debug("get_catalog(): pdict → %s", pdict)
        logger.debug("get_catalog(self=%s): pdict → %s", self, pdict)
        catalog = {}
        logger.debug("get_catalog(self=%s): catalog → %s", self, catalog)
        translation = self.translation
        logger.debug("get_catalog(self=%s): translation → %s", self, translation)
        seen_keys = set()
        logger.debug("get_catalog(): seen_keys → %s", seen_keys)
        logger.debug("get_catalog(self=%s): seen_keys → %s", self, seen_keys)
        while True:
            for key, value in translation._catalog.items():
                if key == "" or key in seen_keys:
                    continue
                if isinstance(key, str):
                    catalog[key] = value
                elif isinstance(key, tuple):
                    msgid, cnt = key
                    pdict.setdefault(msgid, {})[cnt] = value
                else:
                    raise TypeError(key)
                seen_keys.add(key)
            if translation._fallback:
                translation = translation._fallback
            else:
                break

        num_plurals = self._num_plurals
        logger.debug("get_catalog(self=%s): num_plurals → %s", self, num_plurals)
        for k, v in pdict.items():
            catalog[k] = [v.get(i, "") for i in range(num_plurals)]
        logger.debug("<<< Exiting get_catalog()")
        return catalog

    def get_context_data(self, **kwargs):
        logger.debug(">>> Entering get_context_data()")
        return {
            "catalog": self.get_catalog(),
            "formats": get_formats(),
            "plural": self.get_plural(),
        }
        logger.debug("<<< Exiting get_context_data()")

    def render_to_response(self, context, **response_kwargs):
        def indent(s):
            logger.debug(">>> Entering indent(s=%s)", s)
            logger.debug("<<< Exiting indent(s=%s)", s)
            return s.replace("\n", "\n  ")

        with builtin_template_path("i18n_catalog.js").open(encoding="utf-8") as fh:
            template = Engine().from_string(fh.read())
        context["catalog_str"] = (
            indent(json.dumps(context["catalog"], sort_keys=True, indent=2))
            if context["catalog"]
            else None
        )
        context["formats_str"] = indent(
            json.dumps(context["formats"], sort_keys=True, indent=2)
        )

        return HttpResponse(
            template.render(Context(context)), 'text/javascript; charset="utf-8"'
        )

        logger.debug(">>> Entering render_to_response(context=%s)", context)
        logger.debug("<<< Exiting render_to_response(context=%s)", context)

class JSONCatalog(JavaScriptCatalog):
    """
    Return the selected language catalog as a JSON object.

    Receive the same parameters as JavaScriptCatalog and return a response
    with a JSON object of the following format:

        {
            "catalog": {
                # Translations catalog
            },
            "formats": {
                # Language formats for date, time, etc.
            },
            "plural": '...'  # Expression for plural forms, or null.
        }
    """

    def render_to_response(self, context, **response_kwargs):
        return JsonResponse(context)
