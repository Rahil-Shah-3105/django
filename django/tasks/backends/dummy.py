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
        logger.debug(">>> Entering __init__(alias=%s,params=%s)", alias, params)
        self.results = []
        logger.debug("__init__(self=%s,alias=%s,params=%s): self.results → %s", self, alias, params, self.results)
        logger.debug("__init__(alias=%s,params=%s): self.results → %s", alias, params, self.results)
        logger.debug("<<< Exiting __init__(alias=%s,params=%s)", alias, params)

    def _store_result(self, result):
        logger.debug(">>> Entering _store_result(result=%s)", result)
        object.__setattr__(result, "enqueued_at", timezone.now())
        self.results.append(result)
        task_enqueued.send(type(self), task_result=result)
        logger.debug("<<< Exiting _store_result(result=%s)", result)

    def enqueue(self, task, args, kwargs):
        logger.debug(">>> Entering enqueue(task=%s,args=%s,kwargs=%s)", task, args, kwargs)
        logger.debug("enqueue(task=%s,args=%s,kwargs=%s): id → %s", task, args, kwargs, id)
        logger.debug("enqueue(task=%s,args=%s,kwargs=%s): result → %s", task, args, kwargs, result)
        self.validate_task(task)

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
        logger.debug("enqueue(self=%s,task=%s,args=%s,kwargs=%s): status → %s", self, task, args, kwargs, status)
        logger.debug("enqueue(task=%s,args=%s,kwargs=%s): status → %s", task, args, kwargs, status)
        logger.debug("enqueue(self=%s,task=%s,args=%s,kwargs=%s): enqueued_at → %s", self, task, args, kwargs, enqueued_at)
        logger.debug("enqueue(self=%s,task=%s,args=%s,kwargs=%s): started_at → %s", self, task, args, kwargs, started_at)
        logger.debug("enqueue(self=%s,task=%s,args=%s,kwargs=%s): backend → %s", self, task, args, kwargs, backend)
        logger.debug("enqueue(self=%s,task=%s,args=%s,kwargs=%s): last_attempted_at → %s", self, task, args, kwargs, last_attempted_at)
        logger.debug("enqueue(self=%s,task=%s,args=%s,kwargs=%s): finished_at → %s", self, task, args, kwargs, finished_at)

        self._store_result(result)

        # Copy the task to prevent mutation issues.
        logger.debug("<<< Exiting enqueue(task=%s,args=%s,kwargs=%s)", task, args, kwargs)
        return deepcopy(result)

    def get_result(self, result_id):
        # Results are only scoped to the current thread, hence
        logger.debug(">>> Entering get_result(result_id=%s)", result_id)
        # supports_get_result is False.
        try:
            logger.debug("<<< Exiting get_result(result_id=%s)", result_id)
            return next(result for result in self.results if result.id == result_id)
        except StopIteration:
            logger.error("Exception in get_result(result_id=%s)", result_id, exc_info=True)
            raise TaskResultDoesNotExist(result_id) from None

    async def aget_result(self, result_id):
        logger.debug(">>> Entering aget_result(result_id=%s)", result_id)
        try:
            logger.debug("<<< Exiting aget_result(result_id=%s)", result_id)
            return next(result for result in self.results if result.id == result_id)
        except StopIteration:
            logger.error("Exception in aget_result(result_id=%s)", result_id, exc_info=True)
            raise TaskResultDoesNotExist(result_id) from None

    def clear(self):
        logger.debug(">>> Entering clear()")
        logger.debug("<<< Exiting clear()")
        self.results.clear()
