from django.db import connections

from . import Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.database)
def check_database_backends(databases=None, **kwargs):
    logger.debug(">>> Entering check_database_backends(databases=%s)", databases)
    if databases is None:
        return []
    issues = []
    logger.debug("check_database_backends(databases=%s): issues → %s", databases, issues)
    for alias in databases:
        conn = connections[alias]
        logger.debug("check_database_backends(databases=%s): conn → %s", databases, conn)
        issues.extend(conn.validation.check(**kwargs))
    logger.debug("<<< Exiting check_database_backends(databases=%s)", databases)
    return issues
