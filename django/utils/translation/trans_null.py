# These are versions of the functions in django.utils.translation.trans_real
# that don't actually do anything. This is purely for performance, so that
# settings.USE_I18N = False can use this module rather than trans_real.py.

from django.conf import settings
import logging
logger = logging.getLogger("django.contrib.auth")


def gettext(message):
    logger.debug(">>> Entering gettext(message=%s)", message)
    logger.debug("<<< Exiting gettext(message=%s)", message)
    return message


gettext_noop = gettext_lazy = _ = gettext


def ngettext(singular, plural, number):
    logger.debug(">>> Entering ngettext(singular=%s,plural=%s,number=%s)", singular, plural, number)
    if number == 1:
        return singular
    logger.debug("<<< Exiting ngettext(singular=%s,plural=%s,number=%s)", singular, plural, number)
    return plural


ngettext_lazy = ngettext


def pgettext(context, message):
    logger.debug(">>> Entering pgettext(context=%s,message=%s)", context, message)
    logger.debug("<<< Exiting pgettext(context=%s,message=%s)", context, message)
    return gettext(message)


def npgettext(context, singular, plural, number):
    logger.debug(">>> Entering npgettext(context=%s,singular=%s,plural=%s,number=%s)", context, singular, plural, number)
    logger.debug("<<< Exiting npgettext(context=%s,singular=%s,plural=%s,number=%s)", context, singular, plural, number)
    return ngettext(singular, plural, number)


def activate(x):
    logger.debug(">>> Entering activate(x=%s)", x)
    logger.debug("<<< Exiting activate(x=%s)", x)
    return None


def deactivate():
    logger.debug(">>> Entering deactivate()")
    logger.debug("<<< Exiting deactivate()")
    return None


deactivate_all = deactivate


def get_language():
    logger.debug(">>> Entering get_language()")
    logger.debug("<<< Exiting get_language()")
    return settings.LANGUAGE_CODE


def get_language_bidi():
    logger.debug(">>> Entering get_language_bidi()")
    logger.debug("<<< Exiting get_language_bidi()")
    return settings.LANGUAGE_CODE in settings.LANGUAGES_BIDI


def check_for_language(x):
    logger.debug(">>> Entering check_for_language(x=%s)", x)
    logger.debug("<<< Exiting check_for_language(x=%s)", x)
    return True


def get_language_from_request(request, check_path=False):
    logger.debug(">>> Entering get_language_from_request(request=%s,check_path=%s)", request, check_path)
    logger.debug("<<< Exiting get_language_from_request(request=%s,check_path=%s)", request, check_path)
    return settings.LANGUAGE_CODE


def get_language_from_path(request):
    logger.debug(">>> Entering get_language_from_path(request=%s)", request)
    logger.debug("<<< Exiting get_language_from_path(request=%s)", request)
    return None


def get_supported_language_variant(lang_code, strict=False):
    logger.debug(">>> Entering get_supported_language_variant(lang_code=%s,strict=%s)", lang_code, strict)
    if lang_code and lang_code.lower() == settings.LANGUAGE_CODE.lower():
        logger.debug("<<< Exiting get_supported_language_variant(lang_code=%s,strict=%s)", lang_code, strict)
        return lang_code
    else:
        raise LookupError(lang_code)
