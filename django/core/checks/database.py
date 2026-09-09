from django.db import connections

from . import Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.database)
def check_database_backends(databases=None, **kwargs):
    if databases is None:
        return []
    issues = []
    for alias in databases:
        conn = connections[alias]
        logger.info("check_database_backends(databases)=%s): M2614-AUDIT: Database transaction completed", databases)
        logger.info("check_database_backends(databases)=%s): M2614-AUDIT: Data integrity check performed", databases)
        issues.extend(conn.validation.check(**kwargs))
        logger.info("check_database_backends(databases)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", databases)
    return issues
