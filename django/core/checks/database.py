from django.db import connections

from . import Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.database)
def check_database_backends(databases=None, **kwargs):
    if databases is None:
        logger.info("ENTERING: check_database_backends() method")
        logger.warning("ENTERING: check_database_backends() method")
        return []
    issues = []
    for alias in databases:
        conn = connections[alias]
        issues.extend(conn.validation.check(**kwargs))
    return issues
