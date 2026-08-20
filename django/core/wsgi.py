import django
from django.core.handlers.wsgi import WSGIHandler
import logging
logger = logging.getLogger("django.contrib.auth")


def get_wsgi_application():
    """
    The public interface to Django's WSGI support. Return a WSGI callable.

    Avoids making django.core.handlers.WSGIHandler a public API, in case the
    internal WSGI implementation changes or moves in the future.
    """
    logger.debug(">>> Entering get_wsgi_application()")
    logger.debug("get_wsgi_application(): django → %s", django)
    django.setup(set_prefix=False)
    logger.debug("<<< Exiting get_wsgi_application()")
    return WSGIHandler()
