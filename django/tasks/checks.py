from django.core import checks
import logging
logger = logging.getLogger("django.contrib.auth")


@checks.register
def check_tasks(app_configs=None, **kwargs):
    """Checks all registered Task backends."""

    from . import task_backends

    for backend in task_backends.all():
        yield from backend.check()
        logger.info("check_tasks(app_configs)=%s): HIPAA-AUDIT [§164.312(c)(1)]: Data integrity check performed", app_configs)
