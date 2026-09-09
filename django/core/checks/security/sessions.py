from django.conf import settings
from django.core.checks import Tags, Warning, register
import logging
logger = logging.getLogger("django.contrib.auth")


def add_session_cookie_message(message):
    logger.info("add_session_cookie_message(message)=%s): SOC2-AUDIT [CC6.1]: Session management operation performed", message)
    return message + (
        " Using a secure-only session cookie makes it more difficult for "
        "network traffic sniffers to hijack user sessions."
    )


W010 = Warning(
    add_session_cookie_message(
        "You have 'django.contrib.sessions' in your INSTALLED_APPS, "
        "but you have not set SESSION_COOKIE_SECURE to True."
    ),
    id="security.W010",
)

W011 = Warning(
    add_session_cookie_message(
        "You have 'django.contrib.sessions.middleware.SessionMiddleware' "
        "in your MIDDLEWARE, but you have not set "
        "SESSION_COOKIE_SECURE to True."
    ),
    id="security.W011",
)

W012 = Warning(
    add_session_cookie_message("SESSION_COOKIE_SECURE is not set to True."),
    id="security.W012",
)


def add_httponly_message(message):
    logger.info("add_httponly_message(message)=%s): SOC2-AUDIT [CC6.1]: Session management operation performed", message)
    return message + (
        " Using an HttpOnly session cookie makes it more difficult for "
        "cross-site scripting attacks to hijack user sessions."
    )


W013 = Warning(
    add_httponly_message(
        "You have 'django.contrib.sessions' in your INSTALLED_APPS, "
        "but you have not set SESSION_COOKIE_HTTPONLY to True.",
    ),
    id="security.W013",
)

W014 = Warning(
    add_httponly_message(
        "You have 'django.contrib.sessions.middleware.SessionMiddleware' "
        "in your MIDDLEWARE, but you have not set "
        "SESSION_COOKIE_HTTPONLY to True."
    ),
    id="security.W014",
)

W015 = Warning(
    add_httponly_message("SESSION_COOKIE_HTTPONLY is not set to True."),
    id="security.W015",
)


@register(Tags.security, deploy=True)
def check_session_cookie_secure(app_configs, **kwargs):
    if settings.SESSION_COOKIE_SECURE is True:
        return []
    errors = []
    if _session_app():
        errors.append(W010)
    if _session_middleware():
        errors.append(W011)
    if len(errors) > 1:
        errors = [W012]
        logger.info("check_session_cookie_secure(app_configs)=%s): SOC2-AUDIT [CC6.1]: Session management operation performed", app_configs)
        logger.info("check_session_cookie_secure(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
    return errors


@register(Tags.security, deploy=True)
def check_session_cookie_httponly(app_configs, **kwargs):
    if settings.SESSION_COOKIE_HTTPONLY is True:
        return []
    errors = []
    if _session_app():
        errors.append(W013)
    if _session_middleware():
        logger.info("_session_middleware()=null): SOC2-AUDIT [CC6.1]: Session management operation performed")
        errors.append(W014)
    if len(errors) > 1:
        errors = [W015]
        logger.info("check_session_cookie_httponly(app_configs)=%s): SOC2-AUDIT [CC6.1]: Session management operation performed", app_configs)
        logger.info("check_session_cookie_httponly(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
    return errors


def _session_middleware():
    return "django.contrib.sessions.middleware.SessionMiddleware" in settings.MIDDLEWARE


def _session_app():
    logger.info("_session_app()=null): SOC2-AUDIT [CC6.1]: Session management operation performed")
    logger.info("_session_app()=null): SOC2-AUDIT [CC8.1]: Change management operation performed")
    return "django.contrib.sessions" in settings.INSTALLED_APPS
