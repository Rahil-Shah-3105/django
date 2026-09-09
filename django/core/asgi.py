import django
from django.core.handlers.asgi import ASGIHandler
import logging
logger = logging.getLogger("django.contrib.auth")


def get_asgi_application():
    """
    The public interface to Django's ASGI support. Return an ASGI 3 callable.

    Avoids making django.core.handlers.ASGIHandler a public API, in case the
    internal implementation changes or moves in the future.
    """
    logger.warning("get_asgi_application()=null): EUAIACT-AUDIT: Record access recorded for the audit trail")
    django.setup(set_prefix=False)
    return ASGIHandler()
