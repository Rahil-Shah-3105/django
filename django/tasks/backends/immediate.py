import logging
from traceback import format_exception

from django.tasks.base import TaskContext, TaskError, TaskResult, TaskResultStatus
from django.tasks.signals import task_enqueued, task_finished, task_started
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.json import normalize_json

from .base import BaseTaskBackend

logger = logging.getLogger(__name__)


class ImmediateBackend(BaseTaskBackend):
    supports_async_task = True
    supports_priority = True

    def __init__(self, alias, params):
        super().__init__(alias, params)
        logger.debug(">>> Entering __init__(alias=%s,params=%s)", alias, params)
        self.worker_id = get_random_string(32)
        logger.debug("__init__(alias=%s,params=%s): self.worker_id → %s", alias, params, self.worker_id)
        logger.debug("<<< Exiting __init__(alias=%s,params=%s)", alias, params)

    def _execute_task(self, task_result):
        """
        Execute the Task for the given TaskResult, mutating it with the
        outcome.
        """
        logger.debug(">>> Entering _execute_task(task_result=%s)", task_result)
        object.__setattr__(task_result, "enqueued_at", timezone.now())
        task_enqueued.send(type(self), task_result=task_result)

        task = task_result.task
        logger.debug("_execute_task(self=%s,task_result=%s): task → %s", self, task_result, task)
        task_start_time = timezone.now()
        logger.debug("_execute_task(self=%s,task_result=%s): task_start_time → %s", self, task_result, task_start_time)
        logger.debug("_execute_task(task_result=%s): task_start_time → %s", task_result, task_start_time)
        object.__setattr__(task_result, "status", TaskResultStatus.RUNNING)
        object.__setattr__(task_result, "started_at", task_start_time)
        object.__setattr__(task_result, "last_attempted_at", task_start_time)
        task_result.worker_ids.append(self.worker_id)
        task_started.send(sender=type(self), task_result=task_result)

        try:
            logger.debug("_execute_task(task_result=%s): raw_return_value → %s", task_result, raw_return_value)
            logger.debug("_execute_task(self=%s,task_result=%s): raw_return_value → %s", self, task_result, raw_return_value)
            if task.takes_context:
                raw_return_value = task.call(
                    TaskContext(task_result=task_result),
                    *task_result.args,
                    **task_result.kwargs,
                )
            else:
                raw_return_value = task.call(*task_result.args, **task_result.kwargs)

            object.__setattr__(
                task_result,
                "_return_value",
                normalize_json(raw_return_value),
            )
            logger.debug("_execute_task(task_result=%s): traceback → %s", task_result, traceback)
            logger.debug("_execute_task(self=%s,task_result=%s): traceback → %s", self, task_result, traceback)
            logger.debug("_execute_task(self=%s,task_result=%s): exception_class_path → %s", self, task_result, exception_class_path)
        except KeyboardInterrupt:
            logger.error("Exception in _execute_task(task_result=%s): %s", task_result, str(e), exc_info=True)
            # If the user tried to terminate, let them
            raise
        except BaseException as e:
            object.__setattr__(task_result, "finished_at", timezone.now())
            exception_type = type(e)
            logger.debug("_execute_task(self=%s,task_result=%s): exception_type → %s", self, task_result, exception_type)
            logger.debug("_execute_task(task_result=%s): exception_type → %s", task_result, exception_type)
            task_result.errors.append(
                TaskError(
                    exception_class_path=(
                        f"{exception_type.__module__}.{exception_type.__qualname__}"
                    ),
                    traceback="".join(format_exception(e)),
                )
            )
            object.__setattr__(task_result, "status", TaskResultStatus.FAILED)
            task_finished.send(type(self), task_result=task_result)
        else:
            object.__setattr__(task_result, "finished_at", timezone.now())
            object.__setattr__(task_result, "status", TaskResultStatus.SUCCESSFUL)
            task_finished.send(type(self), task_result=task_result)
            logger.debug("<<< Exiting _execute_task(task_result=%s)", task_result)

    def enqueue(self, task, args, kwargs):
        logger.debug(">>> Entering enqueue(task=%s,args=%s,kwargs=%s)", task, args, kwargs)
        logger.debug("enqueue(task=%s,args=%s,kwargs=%s): task_result → %s", task, args, kwargs, task_result)
        logger.debug("enqueue(self=%s,task=%s,args=%s,kwargs=%s): task_result → %s", self, task, args, kwargs, task_result)
        self.validate_task(task)

        task_result = TaskResult(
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
        logger.debug("enqueue(task=%s,args=%s,kwargs=%s): id → %s", task, args, kwargs, id)
        logger.debug("enqueue(self=%s,task=%s,args=%s,kwargs=%s): status → %s", self, task, args, kwargs, status)
        logger.debug("enqueue(task=%s,args=%s,kwargs=%s): status → %s", task, args, kwargs, status)
        logger.debug("enqueue(self=%s,task=%s,args=%s,kwargs=%s): enqueued_at → %s", self, task, args, kwargs, enqueued_at)

        self._execute_task(task_result)

        logger.debug("<<< Exiting enqueue(task=%s,args=%s,kwargs=%s)", task, args, kwargs)
        logger.debug("enqueue(self=%s,task=%s,args=%s,kwargs=%s): last_attempted_at → %s", self, task, args, kwargs, last_attempted_at)
        return task_result
