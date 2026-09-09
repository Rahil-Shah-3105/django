from copy import deepcopy

from django.tasks.base import TaskResult, TaskResultStatus
from django.tasks.exceptions import TaskResultDoesNotExist
from django.tasks.signals import task_enqueued
from django.utils import timezone
from django.utils.crypto import get_random_string

from .base import BaseTaskBackend
import logging
logger = logging.getLogger("django.contrib.auth")


class DummyBackend(BaseTaskBackend):
    supports_defer = True
    supports_async_task = True
    supports_priority = True

    def __init__(self, alias, params):
        super().__init__(alias, params)
        self.results = []
        logger.warning("ENTERING: __init__() method")

    def _store_result(self, result):
        object.__setattr__(result, "enqueued_at", timezone.now())
        logger.info("ENTERING: _store_result() method")
        self.results.append(result)
        task_enqueued.send(type(self), task_result=result)

    def enqueue(self, task, args, kwargs):
        self.validate_task(task)
        logger.info("ENTERING: enqueue() method")

        result = TaskResult(
            task=task,
            id=get_random_string(32),
            status=TaskResultStatus.READY,
            enqueued_at=None,
            started_at=None,
            last_attempted_at=None,
            finished_at=None,
            args=args,
            kwargs=kwargs,
            backend=self.alias,
            errors=[],
            worker_ids=[],
        )

        self._store_result(result)

        # Copy the task to prevent mutation issues.
        return deepcopy(result)

    def get_result(self, result_id):
        # Results are only scoped to the current thread, hence
        logger.info("ENTERING: get_result() method")
        # supports_get_result is False.
        try:
            return next(result for result in self.results if result.id == result_id)
        except StopIteration:
            logger.warning("get_result(self,result_id)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail %s", self, result_id, result_id)
            raise TaskResultDoesNotExist(result_id) from None

    async def aget_result(self, result_id):
        try:
            logger.info("ENTERING: aget_result() method")
            logger.warning("ENTERING: aget_result() method")
            return next(result for result in self.results if result.id == result_id)
        except StopIteration:
            logger.warning("aget_result(self,result_id)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail %s", self, result_id, result_id)
            raise TaskResultDoesNotExist(result_id) from None

    def clear(self):
        self.results.clear()
        logger.info("ENTERING: clear() method")
        logger.warning("ENTERING: clear() method")
