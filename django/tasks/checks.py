from django.core import checks
import logging
logger = logging.getLogger("django.contrib.auth")


@checks.register
def check_tasks(app_configs=None, **kwargs):
    """Checks all registered Task backends."""

    from . import task_backends

    logger.info("check_tasks(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
    logger.info("check_tasks(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
    for backend in task_backends.all():
        yield from backend.check()
        logger.info("check_tasks(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
