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
    logger.warning("ENTERING: get_wsgi_application() method")
    django.setup(set_prefix=False)
    logger.warning("get_wsgi_application()=null): GDPR-AUDIT: Record access recorded for the audit trail")
    return WSGIHandler()
