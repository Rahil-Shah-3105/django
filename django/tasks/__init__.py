from django.utils.connection import BaseConnectionHandler, ConnectionProxy
from django.utils.module_loading import import_string

from . import checks, signals  # NOQA
from .base import (
    DEFAULT_TASK_BACKEND_ALIAS,
    DEFAULT_TASK_QUEUE_NAME,
    Task,
    TaskContext,
    TaskResult,
    TaskResultStatus,
    task,
)
from .exceptions import InvalidTaskBackend
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = [
    "DEFAULT_TASK_BACKEND_ALIAS",
    "DEFAULT_TASK_QUEUE_NAME",
    "default_task_backend",
    "task",
    "task_backends",
    "Task",
    "TaskContext",
    "TaskResult",
    "TaskResultStatus",
]


class TaskBackendHandler(BaseConnectionHandler):
    settings_name = "TASKS"
    exception_class = InvalidTaskBackend

    def create_connection(self, alias):
        logger.debug(">>> Entering create_connection(alias=%s)", alias)
        logger.debug("create_connection(self=%s,alias=%s): backend_cls → %s", self, alias, backend_cls)
        logger.debug("create_connection(alias=%s): backend_cls → %s", alias, backend_cls)
        params = self.settings[alias]
        logger.debug("create_connection(self=%s,alias=%s): params → %s", self, alias, params)
        backend = params["BACKEND"]
        logger.debug("create_connection(alias=%s): backend → %s", alias, backend)
        logger.debug("create_connection(self=%s,alias=%s): backend → %s", self, alias, backend)
        try:
            backend_cls = import_string(backend)
        except ImportError as e:
            logger.error("Exception in create_connection(alias=%s): %s", alias, str(e), exc_info=True)
            raise InvalidTaskBackend(f"Could not find backend '{backend}': {e}") from e
        logger.debug("<<< Exiting create_connection(alias=%s)", alias)
        return backend_cls(alias=alias, params=params)


task_backends = TaskBackendHandler()

default_task_backend = ConnectionProxy(task_backends, DEFAULT_TASK_BACKEND_ALIAS)
