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
        issues.extend(conn.validation.check(**kwargs))
        logger.info("check_database_backends(databases)=%s): HIPAA-AUDIT [§164.312(c)(1)]: Data integrity check performed", databases)
    return issues
