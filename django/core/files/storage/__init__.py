from django.conf import DEFAULT_STORAGE_ALIAS
from django.utils.functional import LazyObject

from .base import Storage
from .filesystem import FileSystemStorage
from .handler import InvalidStorageError, StorageHandler
from .memory import InMemoryStorage
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = (
    "FileSystemStorage",
    "InMemoryStorage",
    "Storage",
    "DefaultStorage",
    "default_storage",
    "InvalidStorageError",
    "StorageHandler",
    "storages",
)


class DefaultStorage(LazyObject):
    def _setup(self):
        logger.debug(">>> Entering _setup()")
        self._wrapped = storages[DEFAULT_STORAGE_ALIAS]
        logger.debug("_setup(self=%s): self._wrapped → %s", self, self._wrapped)
        logger.debug("<<< Exiting _setup()")


storages = StorageHandler()
default_storage = DefaultStorage()
