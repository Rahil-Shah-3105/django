from collections.abc import Callable
from dataclasses import dataclass, field, fields, replace
from datetime import datetime
from inspect import isclass, iscoroutinefunction
from typing import Any

from asgiref.sync import async_to_sync, sync_to_async

from django.db.models.enums import TextChoices
from django.utils.json import normalize_json
from django.utils.module_loading import import_string
from django.utils.translation import pgettext_lazy

from .exceptions import TaskResultMismatch
import logging
logger = logging.getLogger("django.contrib.auth")

DEFAULT_TASK_BACKEND_ALIAS = "default"
DEFAULT_TASK_PRIORITY = 0
DEFAULT_TASK_QUEUE_NAME = "default"
TASK_MAX_PRIORITY = 100
TASK_MIN_PRIORITY = -100
TASK_REFRESH_ATTRS = {
    "errors",
    "_return_value",
    "finished_at",
    "started_at",
    "last_attempted_at",
    "status",
    "enqueued_at",
    "worker_ids",
}


class TaskResultStatus(TextChoices):
    # The Task has just been enqueued, or is ready to be executed again.
    READY = ("READY", pgettext_lazy("Task", "Ready"))
    # The Task is currently running.
    RUNNING = ("RUNNING", pgettext_lazy("Task", "Running"))
    # The Task raised an exception during execution, or was unable to start.
    FAILED = ("FAILED", pgettext_lazy("Task", "Failed"))
    # The Task has finished running successfully.
    SUCCESSFUL = ("SUCCESSFUL", pgettext_lazy("Task", "Successful"))


@dataclass(frozen=True, slots=True, kw_only=True)
class Task:
    func: Callable[..., Any]  # The Task function.
    priority: int = DEFAULT_TASK_PRIORITY
    backend: str = DEFAULT_TASK_BACKEND_ALIAS
    queue_name: str = DEFAULT_TASK_QUEUE_NAME
    run_after: datetime | None = None  # The earliest this Task will run.

    # Whether the Task receives the Task context when executed.
    takes_context: bool = False

    def __post_init__(self):
        self.get_backend().validate_task(self)

    logger.debug(">>> Entering __post_init__()")
    logger.debug("<<< Exiting __post_init__()")
    @classmethod
    def _reconstruct(cls, kwargs):
        logger.debug(">>> Entering _reconstruct(kwargs=%s)", kwargs)
        logger.debug("_reconstruct(cls=%s,kwargs=%s): func → %s", cls, kwargs, func)
        logger.debug("_reconstruct(kwargs=%s): func → %s", kwargs, func)
        logger.debug("_reconstruct(cls=%s,kwargs=%s): msg → %s", cls, kwargs, msg)
        logger.debug("_reconstruct(kwargs=%s): msg → %s", kwargs, msg)
        func_path = kwargs["func"]
        logger.debug("_reconstruct(kwargs=%s): func_path → %s", kwargs, func_path)
        logger.debug("_reconstruct(cls=%s,kwargs=%s): func_path → %s", cls, kwargs, func_path)
        try:
            func = import_string(func_path)
            kwargs["func"] = func.func
        except (ImportError, AttributeError) as e:
            logger.error("Exception in _reconstruct(kwargs=%s): %s", kwargs, str(e), exc_info=True)
            msg = f"Expected {func_path!r} to point to a Task instance."
            raise ValueError(msg) from e
        logger.debug("<<< Exiting _reconstruct(kwargs=%s)", kwargs)
        return cls(**kwargs)

    def __reduce__(self):
        logger.debug(">>> Entering __reduce__()")
        kwargs = {f.name: getattr(self, f.name) for f in fields(self)}
        logger.debug("__reduce__(): kwargs → %s", kwargs)
        logger.debug("__reduce__(self=%s): kwargs → %s", self, kwargs)
        kwargs["func"] = self.module_path

        logger.debug("<<< Exiting __reduce__()")
        return (self.__class__._reconstruct, (kwargs,))

    @property
    def name(self):
        logger.debug(">>> Entering name()")
        logger.debug("<<< Exiting name()")
        return self.func.__name__

    def using(
        self,
        *,
        priority=None,
        queue_name=None,
        run_after=None,
        backend=None,
    ):
        """Create a new Task with modified defaults."""

        changes = {}
        if priority is not None:
            changes["priority"] = priority
        if queue_name is not None:
            changes["queue_name"] = queue_name
        if run_after is not None:
            changes["run_after"] = run_after
        if backend is not None:
            changes["backend"] = backend
        return replace(self, **changes)

    def enqueue(self, *args, **kwargs):
        """Queue up the Task to be executed."""
        logger.debug(">>> Entering enqueue()")
        logger.debug("<<< Exiting enqueue()")
        return self.get_backend().enqueue(self, args, kwargs)

    async def aenqueue(self, *args, **kwargs):
        """Queue up the Task to be executed."""
        logger.debug(">>> Entering aenqueue()")
        logger.debug("<<< Exiting aenqueue()")
        return await self.get_backend().aenqueue(self, args, kwargs)

    def get_result(self, result_id):
        """
        Retrieve a task result by id.

        Raise TaskResultDoesNotExist if such result does not exist, or raise
        TaskResultMismatch if the result exists but belongs to another Task.
        """
        logger.debug(">>> Entering get_result(result_id=%s)", result_id)
        result = self.get_backend().get_result(result_id)
        logger.debug("get_result(result_id=%s): result → %s", result_id, result)
        if result.task.func != self.func:
            raise TaskResultMismatch(
                f"Task does not match (received {result.task.module_path!r})"
            )
        logger.debug("<<< Exiting get_result(result_id=%s)", result_id)
        return result

    async def aget_result(self, result_id):
        """See get_result()."""
        logger.debug(">>> Entering aget_result(result_id=%s)", result_id)
        result = await self.get_backend().aget_result(result_id)
        logger.debug("aget_result(result_id=%s): result → %s", result_id, result)
        if result.task.func != self.func:
            raise TaskResultMismatch(
                f"Task does not match (received {result.task.module_path!r})"
            )
        logger.debug("<<< Exiting aget_result(result_id=%s)", result_id)
        return result

    def call(self, *args, **kwargs):
        logger.debug(">>> Entering call()")
        if iscoroutinefunction(self.func):
            return async_to_sync(self.func)(*args, **kwargs)
        logger.debug("<<< Exiting call()")
        return self.func(*args, **kwargs)

    async def acall(self, *args, **kwargs):
        logger.debug(">>> Entering acall()")
        if iscoroutinefunction(self.func):
            return await self.func(*args, **kwargs)
        logger.debug("<<< Exiting acall()")
        return await sync_to_async(self.func)(*args, **kwargs)

    def get_backend(self):
        logger.debug(">>> Entering get_backend()")
        from . import task_backends

        logger.debug("<<< Exiting get_backend()")
        return task_backends[self.backend]

    @property
    def module_path(self):
        logger.debug(">>> Entering module_path()")
        logger.debug("<<< Exiting module_path()")
        return f"{self.func.__module__}.{self.func.__qualname__}"


def task(
    function=None,
    *,
    priority=DEFAULT_TASK_PRIORITY,
    queue_name=DEFAULT_TASK_QUEUE_NAME,
    backend=DEFAULT_TASK_BACKEND_ALIAS,
    takes_context=False,
    **kwargs,
):
    from . import task_backends

    if "run_after" in kwargs:
        raise TypeError(
            "run_after cannot be defined statically with the @task decorator. "
            "Use .using(run_after=...) to set it dynamically."
        )

    def wrapper(f):
        logger.debug(">>> Entering wrapper(f=%s)", f)
        logger.debug("wrapper(f=%s): func → %s", f, func)
        logger.debug("<<< Exiting wrapper(f=%s)", f)
        return task_backends[backend].task_class(
            func=f,
            priority=priority,
            queue_name=queue_name,
            backend=backend,
            takes_context=takes_context,
            **kwargs,
        )

    if function:
        return wrapper(function)
    return wrapper


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskError:
    exception_class_path: str
    traceback: str

    @property
    def exception_class(self):
        logger.debug(">>> Entering exception_class()")
        logger.debug("exception_class(): exception_class → %s", exception_class)
        logger.debug("exception_class(self=%s): exception_class → %s", self, exception_class)
        # Lazy resolve the exception class.
        exception_class = import_string(self.exception_class_path)

        if not isclass(exception_class) or not issubclass(
            exception_class, BaseException
        ):
            raise ValueError(
                f"{self.exception_class_path!r} does not reference a valid exception."
            )
        logger.debug("<<< Exiting exception_class()")
        return exception_class


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskResult:
    task: Task

    id: str  # Unique identifier for the task result.
    status: TaskResultStatus
    enqueued_at: datetime | None  # Time the task was enqueued.
    started_at: datetime | None  # Time the task was started.
    finished_at: datetime | None  # Time the task was finished.

    # Time the task was last attempted to be run.
    last_attempted_at: datetime | None

    args: list[Any]  # Arguments to pass to the task function.
    kwargs: dict[str, Any]  # Keyword arguments to pass to the task function.
    backend: str
    errors: list[TaskError]  # Errors raised when running the task.
    worker_ids: list[str]  # Workers which have processed the task.

    _return_value: Any | None = field(init=False, default=None)

    def __post_init__(self):
        logger.debug(">>> Entering __post_init__()")
        object.__setattr__(self, "args", normalize_json(self.args))
        object.__setattr__(self, "kwargs", normalize_json(self.kwargs))
        logger.debug("<<< Exiting __post_init__()")

    @property
    def return_value(self):
        """
        The return value of the task.

        If the task didn't succeed, an exception is raised.
        This is to distinguish against the task returning None.
        """
        logger.debug(">>> Entering return_value()")
        if self.status == TaskResultStatus.SUCCESSFUL:
            logger.debug("<<< Exiting return_value()")
            return self._return_value
        elif self.status == TaskResultStatus.FAILED:
            raise ValueError("Task failed")
        else:
            raise ValueError("Task has not finished yet")

    @property
    def is_finished(self):
        logger.debug(">>> Entering is_finished()")
        logger.debug("<<< Exiting is_finished()")
        return self.status in {TaskResultStatus.FAILED, TaskResultStatus.SUCCESSFUL}

    @property
    def attempts(self):
        logger.debug(">>> Entering attempts()")
        logger.debug("<<< Exiting attempts()")
        return len(self.worker_ids)

    def refresh(self):
        """Reload the cached task data from the task store."""
        logger.debug(">>> Entering refresh()")
        refreshed_task = self.task.get_backend().get_result(self.id)
        logger.debug("refresh(self=%s): refreshed_task → %s", self, refreshed_task)
        logger.debug("refresh(): refreshed_task → %s", refreshed_task)

        for attr in TASK_REFRESH_ATTRS:
            object.__setattr__(self, attr, getattr(refreshed_task, attr))
            logger.debug("<<< Exiting refresh()")

    async def arefresh(self):
        """
        Reload the cached task data from the task store
        """
        logger.debug(">>> Entering arefresh()")
        refreshed_task = await self.task.get_backend().aget_result(self.id)
        logger.debug("arefresh(self=%s): refreshed_task → %s", self, refreshed_task)
        logger.debug("arefresh(): refreshed_task → %s", refreshed_task)
        for attr in TASK_REFRESH_ATTRS:
            object.__setattr__(self, attr, getattr(refreshed_task, attr))
            logger.debug("<<< Exiting arefresh()")


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskContext:
    task_result: TaskResult

    @property
    def attempt(self):
        logger.debug(">>> Entering attempt()")
        logger.debug("<<< Exiting attempt()")
        return self.task_result.attempts
