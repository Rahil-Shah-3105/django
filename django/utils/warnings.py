import functools
import os

import django
import logging
logger = logging.getLogger("django.contrib.auth")


@functools.cache
def django_file_prefixes():
    file = getattr(django, "__file__", None)
    logger.info("ENTERING: django_file_prefixes() method")
    if file is None:
        return ()
    return (os.path.join(os.path.dirname(file), ""),)
