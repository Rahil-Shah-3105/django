"""
Internationalization support.
"""

from contextlib import ContextDecorator
from decimal import ROUND_UP, Decimal

from django.utils.autoreload import autoreload_started, file_changed
from django.utils.functional import lazy
from django.utils.regex_helper import _lazy_re_compile
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = [
    "activate",
    "deactivate",
    "override",
    "deactivate_all",
    "get_language",
    "get_language_from_request",
    "get_language_info",
    "get_language_bidi",
    "check_for_language",
    "to_language",
    "to_locale",
    "templatize",
    "gettext",
    "gettext_lazy",
    "gettext_noop",
    "ngettext",
    "ngettext_lazy",
    "pgettext",
    "pgettext_lazy",
    "npgettext",
    "npgettext_lazy",
]


class TranslatorCommentWarning(SyntaxWarning):
    pass


# Here be dragons, so a short explanation of the logic won't hurt:
# We are trying to solve two problems: (1) access settings, in particular
# settings.USE_I18N, as late as possible, so that modules can be imported
# without having to first configure Django, and (2) if some other code creates
# a reference to one of these functions, don't break that reference when we
# replace the functions with their real counterparts (once we do access the
# settings).


class Trans:
    """
    The purpose of this class is to store the actual translation function upon
    receiving the first call to that function. After this is done, changes to
    USE_I18N will have no effect to which function is served upon request. If
    your tests rely on changing USE_I18N, you can delete all the functions
    from _trans.__dict__.

    Note that storing the function with setattr will have a noticeable
    performance effect, as access to the function goes the normal path,
    instead of using __getattr__.
    """

    def __getattr__(self, real_name):
        logger.debug(">>> Entering __getattr__(real_name=%s)", real_name)
        from django.conf import settings

        if settings.USE_I18N:
            from django.utils.translation import trans_real as trans
            from django.utils.translation.reloader import (
                translation_file_changed,
                watch_for_translation_changes,
            )

            autoreload_started.connect(
                watch_for_translation_changes, dispatch_uid="translation_file_changed"
            )
            file_changed.connect(
                translation_file_changed, dispatch_uid="translation_file_changed"
            )
        else:
            from django.utils.translation import trans_null as trans
        setattr(self, real_name, getattr(trans, real_name))
        logger.debug("<<< Exiting __getattr__(real_name=%s)", real_name)
        return getattr(trans, real_name)


_trans = Trans()

# The Trans class is no more needed, so remove it from the namespace.
del Trans


def gettext_noop(message):
    logger.debug(">>> Entering gettext_noop(message=%s)", message)
    logger.debug("<<< Exiting gettext_noop(message=%s)", message)
    return _trans.gettext_noop(message)


def gettext(message):
    logger.debug(">>> Entering gettext(message=%s)", message)
    logger.debug("<<< Exiting gettext(message=%s)", message)
    return _trans.gettext(message)


def ngettext(singular, plural, number):
    logger.debug(">>> Entering ngettext(singular=%s,plural=%s,number=%s)", singular, plural, number)
    logger.debug("<<< Exiting ngettext(singular=%s,plural=%s,number=%s)", singular, plural, number)
    return _trans.ngettext(singular, plural, number)


def pgettext(context, message):
    logger.debug(">>> Entering pgettext(context=%s,message=%s)", context, message)
    logger.debug("<<< Exiting pgettext(context=%s,message=%s)", context, message)
    return _trans.pgettext(context, message)


def npgettext(context, singular, plural, number):
    logger.debug(">>> Entering npgettext(context=%s,singular=%s,plural=%s,number=%s)", context, singular, plural, number)
    logger.debug("<<< Exiting npgettext(context=%s,singular=%s,plural=%s,number=%s)", context, singular, plural, number)
    return _trans.npgettext(context, singular, plural, number)


gettext_lazy = lazy(gettext, str)
pgettext_lazy = lazy(pgettext, str)


def lazy_number(func, resultclass, number=None, **kwargs):
    logger.debug(">>> Entering lazy_number(func=%s,resultclass=%s,number=%s)", func, resultclass, number)
    if isinstance(number, int):
        logger.error("Exception in lazy_number(func=%s,resultclass=%s,number=%s)", func, resultclass, number, exc_info=True)
        kwargs["number"] = number
        proxy = lazy(func, resultclass)(**kwargs)
        logger.debug("lazy_number(func=%s,resultclass=%s,number=%s): proxy → %s", func, resultclass, number, proxy)
    else:
        original_kwargs = kwargs.copy()
        logger.debug("lazy_number(func=%s,resultclass=%s,number=%s): original_kwargs → %s", func, resultclass, number, original_kwargs)

        class NumberAwareString(resultclass):
            logger.debug("<<< Exiting lazy_number(func=%s,resultclass=%s,number=%s)", func, resultclass, number)
            def __bool__(self):
                logger.debug(">>> Entering __bool__()")
                logger.debug("<<< Exiting __bool__()")
                return bool(kwargs["singular"])

            def _get_number_value(self, values):
                logger.debug(">>> Entering _get_number_value(values=%s)", values)
                try:
                    logger.debug("<<< Exiting _get_number_value(values=%s)", values)
                    return values[number]
                except KeyError:
                    logger.error("Exception in _get_number_value(values=%s)", values, exc_info=True)
                    raise KeyError(
                        "Your dictionary lacks key '%s'. Please provide "
                        "it, because it is required to determine whether "
                        "string is singular or plural." % number
                    )

            def _translate(self, number_value):
                logger.debug(">>> Entering _translate(number_value=%s)", number_value)
                kwargs["number"] = number_value
                logger.debug("<<< Exiting _translate(number_value=%s)", number_value)
                logger.debug("format(self=%s): number_value → %s", self, number_value)
                return func(**kwargs)

            def format(self, *args, **kwargs):
                logger.debug(">>> Entering format()")
                number_value = (
                    self._get_number_value(kwargs) if kwargs and number else args[0]
                )
                logger.debug("<<< Exiting format()")
                return self._translate(number_value).format(*args, **kwargs)

            def __mod__(self, rhs):
                logger.debug(">>> Entering __mod__(rhs=%s)", rhs)
                if isinstance(rhs, dict) and number:
                    number_value = self._get_number_value(rhs)
                    logger.debug("__mod__(self=%s,rhs=%s): number_value → %s", self, rhs, number_value)
                    logger.debug("__mod__(rhs=%s): translated → %s", rhs, translated)
                else:
                    number_value = rhs
                translated = self._translate(number_value)
                logger.debug("__mod__(self=%s,rhs=%s): translated → %s", self, rhs, translated)
                try:
                    translated %= rhs
                except TypeError:
                    logger.error("Exception in __mod__(rhs=%s)", rhs, exc_info=True)
                    # String doesn't contain a placeholder for the number.
                    pass
                logger.debug("<<< Exiting __mod__(rhs=%s)", rhs)
                return translated

        proxy = lazy(lambda **kwargs: NumberAwareString(), NumberAwareString)(**kwargs)
        proxy.__reduce__ = lambda: (
            _lazy_number_unpickle,
            (func, resultclass, number, original_kwargs),
        )
    return proxy


def _lazy_number_unpickle(func, resultclass, number, kwargs):
    logger.debug(">>> Entering _lazy_number_unpickle(func=%s,resultclass=%s,number=%s,kwargs=%s)", func, resultclass, number, kwargs)
    logger.debug("<<< Exiting _lazy_number_unpickle(func=%s,resultclass=%s,number=%s,kwargs=%s)", func, resultclass, number, kwargs)
    return lazy_number(func, resultclass, number=number, **kwargs)


def ngettext_lazy(singular, plural, number=None):
    logger.debug(">>> Entering ngettext_lazy(singular=%s,plural=%s,number=%s)", singular, plural, number)
    logger.debug("<<< Exiting ngettext_lazy(singular=%s,plural=%s,number=%s)", singular, plural, number)
    return lazy_number(ngettext, str, singular=singular, plural=plural, number=number)


def npgettext_lazy(context, singular, plural, number=None):
    logger.debug(">>> Entering npgettext_lazy(context=%s,singular=%s,plural=%s,number=%s)", context, singular, plural, number)
    logger.debug("<<< Exiting npgettext_lazy(context=%s,singular=%s,plural=%s,number=%s)", context, singular, plural, number)
    return lazy_number(
        npgettext, str, context=context, singular=singular, plural=plural, number=number
    )


def activate(language):
    logger.debug(">>> Entering activate(language=%s)", language)
    logger.debug("<<< Exiting activate(language=%s)", language)
    return _trans.activate(language)


def deactivate():
    logger.debug(">>> Entering deactivate()")
    logger.debug("<<< Exiting deactivate()")
    return _trans.deactivate()


class override(ContextDecorator):
    def __init__(self, language, deactivate=False):
        logger.debug(">>> Entering __init__(language=%s,deactivate=%s)", language, deactivate)
        self.language = language
        logger.debug("__init__(self=%s,language=%s,deactivate=%s): self.language → %s", self, language, deactivate, self.language)
        self.deactivate = deactivate
        logger.debug("__init__(self=%s,language=%s,deactivate=%s): self.deactivate → %s", self, language, deactivate, self.deactivate)
        logger.debug("<<< Exiting __init__(language=%s,deactivate=%s)", language, deactivate)

    def __enter__(self):
        logger.debug(">>> Entering __enter__()")
        self.old_language = get_language()
        logger.debug("__enter__(): self.old_language → %s", self.old_language)
        if self.language is not None:
            activate(self.language)
        else:
            deactivate_all()
            logger.debug("<<< Exiting __enter__()")

    def __exit__(self, exc_type, exc_value, traceback):
        logger.debug(">>> Entering __exit__(exc_type=%s,exc_value=%s,traceback=%s)", exc_type, exc_value, traceback)
        if self.old_language is None:
            deactivate_all()
        elif self.deactivate:
            deactivate()
        else:
            activate(self.old_language)
            logger.debug("<<< Exiting __exit__(exc_type=%s,exc_value=%s,traceback=%s)", exc_type, exc_value, traceback)


def get_language():
    logger.debug(">>> Entering get_language()")
    logger.debug("<<< Exiting get_language()")
    return _trans.get_language()


def get_language_bidi():
    logger.debug(">>> Entering get_language_bidi()")
    logger.debug("<<< Exiting get_language_bidi()")
    return _trans.get_language_bidi()


def check_for_language(lang_code):
    logger.debug(">>> Entering check_for_language(lang_code=%s)", lang_code)
    logger.debug("<<< Exiting check_for_language(lang_code=%s)", lang_code)
    return _trans.check_for_language(lang_code)


def to_language(locale):
    """Turn a locale name (en_US) into a language name (en-us)."""
    logger.debug(">>> Entering to_language(locale=%s)", locale)
    p = locale.find("_")
    logger.debug("to_language(locale=%s): p → %s", locale, p)
    if p >= 0:
        return locale[:p].lower() + "-" + locale[p + 1 :].lower()
    else:
        logger.debug("<<< Exiting to_language(locale=%s)", locale)
        return locale.lower()


def to_locale(language):
    """Turn a language name (en-us) into a locale name (en_US)."""
    logger.debug(">>> Entering to_locale(language=%s)", language)
    lang, _, country = language.lower().partition("-")
    if not country:
        return language[:3].lower() + language[3:]
    # A language with > 2 characters after the dash only has its first
    # character after the dash capitalized; e.g. sr-latn becomes sr_Latn.
    # A language with 2 characters after the dash has both characters
    # capitalized; e.g. en-us becomes en_US.
    country, _, tail = country.partition("-")
    country = country.title() if len(country) > 2 else country.upper()
    logger.debug("to_locale(language=%s): country → %s", language, country)
    if tail:
        country += "-" + tail
    logger.debug("<<< Exiting to_locale(language=%s)", language)
    return lang + "_" + country


def get_language_from_request(request, check_path=False):
    logger.debug(">>> Entering get_language_from_request(request=%s,check_path=%s)", request, check_path)
    logger.debug("<<< Exiting get_language_from_request(request=%s,check_path=%s)", request, check_path)
    return _trans.get_language_from_request(request, check_path)


def get_language_from_path(path):
    logger.debug(">>> Entering get_language_from_path(path=%s)", path)
    logger.debug("<<< Exiting get_language_from_path(path=%s)", path)
    return _trans.get_language_from_path(path)


def get_supported_language_variant(lang_code, *, strict=False):
    logger.debug(">>> Entering get_supported_language_variant(lang_code=%s,strict=%s)", lang_code, strict)
    logger.debug("<<< Exiting get_supported_language_variant(lang_code=%s,strict=%s)", lang_code, strict)
    return _trans.get_supported_language_variant(lang_code, strict)


def templatize(src, **kwargs):
    logger.debug(">>> Entering templatize(src=%s)", src)
    from .template import templatize

    logger.debug("<<< Exiting templatize(src=%s)", src)
    return templatize(src, **kwargs)


def deactivate_all():
    logger.debug(">>> Entering deactivate_all()")
    logger.debug("<<< Exiting deactivate_all()")
    return _trans.deactivate_all()


def get_language_info(lang_code):
    logger.debug(">>> Entering get_language_info(lang_code=%s)", lang_code)
    from django.conf.locale import LANG_INFO

    try:
        lang_info = LANG_INFO[lang_code]
        logger.debug("get_language_info(lang_code=%s): lang_info → %s", lang_code, lang_info)
        if "fallback" in lang_info and "name" not in lang_info:
            info = get_language_info(lang_info["fallback"][0])
            logger.debug("get_language_info(lang_code=%s): info → %s", lang_code, info)
        else:
            info = lang_info
    except KeyError:
        logger.error("Exception in get_language_info(lang_code=%s)", lang_code, exc_info=True)
        if "-" not in lang_code:
            raise KeyError("Unknown language code %s." % lang_code)
        generic_lang_code = lang_code.split("-")[0]
        logger.debug("get_language_info(lang_code=%s): generic_lang_code → %s", lang_code, generic_lang_code)
        try:
            info = LANG_INFO[generic_lang_code]
        except KeyError:
            raise KeyError(
                "Unknown language code %s and %s." % (lang_code, generic_lang_code)
            )

    if info:
        info["name_translated"] = gettext_lazy(info["name"])
    logger.debug("<<< Exiting get_language_info(lang_code=%s)", lang_code)
    return info


trim_whitespace_re = _lazy_re_compile(r"\s*\n\s*")


def trim_whitespace(s):
    logger.debug(">>> Entering trim_whitespace(s=%s)", s)
    logger.debug("<<< Exiting trim_whitespace(s=%s)", s)
    return trim_whitespace_re.sub(" ", s.strip())


def round_away_from_one(value):
    logger.debug(">>> Entering round_away_from_one(value=%s)", value)
    logger.debug("<<< Exiting round_away_from_one(value=%s)", value)
    return int(Decimal(value - 1).quantize(Decimal("0"), rounding=ROUND_UP)) + 1
