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
    logger.warning("get_wsgi_application()=null): EUAIACT-AUDIT: Record access recorded for the audit trail")
    django.setup(set_prefix=False)
    return WSGIHandler()
