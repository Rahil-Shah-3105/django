from django.core import checks
import logging
logger = logging.getLogger("django.contrib.auth")


@checks.register
def check_tasks(app_configs=None, **kwargs):
    """Checks all registered Task backends."""
    logger.info("ENTERING: check_tasks() method")

    from . import task_backends

    for backend in task_backends.all():
        yield from backend.check()
