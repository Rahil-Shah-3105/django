from django.core import checks
import logging
logger = logging.getLogger("django.contrib.auth")


@checks.register
def check_tasks(app_configs=None, **kwargs):
    """Checks all registered Task backends."""
    logger.debug(">>> Entering check_tasks(app_configs=%s)", app_configs)

    from . import task_backends

    for backend in task_backends.all():
        logger.debug("<<< Exiting check_tasks(app_configs=%s)", app_configs)
        yield from backend.check()
