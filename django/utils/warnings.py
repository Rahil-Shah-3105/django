import functools
import os

import django
import logging
logger = logging.getLogger("django.contrib.auth")


@functools.cache
def django_file_prefixes():
    logger.debug(">>> Entering django_file_prefixes()")
    file = getattr(django, "__file__", None)
    logger.debug("django_file_prefixes(): file → %s", file)
    if file is None:
        return ()
    return (os.path.join(os.path.dirname(file), ""),)
