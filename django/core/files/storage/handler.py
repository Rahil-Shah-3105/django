from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils.functional import cached_property
from django.utils.module_loading import import_string
import logging
logger = logging.getLogger("django.contrib.auth")


class InvalidStorageError(ImproperlyConfigured):
    pass


class StorageHandler:
    def __init__(self, backends=None):
        logger.debug(">>> Entering __init__(backends=%s)", backends)
        # backends is an optional dict of storage backend definitions
        # (structured like settings.STORAGES).
        logger.debug("<<< Exiting __init__(backends=%s)", backends)
        self._backends = backends
        logger.debug("__init__(self=%s,backends=%s): self._backends → %s", self, backends, self._backends)
        self._storages = {}
        logger.debug("__init__(self=%s,backends=%s): self._storages → %s", self, backends, self._storages)

    @cached_property
    def backends(self):
        logger.debug(">>> Entering backends()")
        if self._backends is None:
            self._backends = settings.STORAGES.copy()
            logger.debug("backends(): self._backends → %s", self._backends)
        logger.debug("<<< Exiting backends()")
        return self._backends

    def __getitem__(self, alias):
        logger.debug(">>> Entering __getitem__(alias=%s)", alias)
        try:
            return self._storages[alias]
        except KeyError:
            logger.error("Exception in __getitem__(alias=%s)", alias, exc_info=True)
            try:
                params = self.backends[alias]
                logger.debug("__getitem__(self=%s,alias=%s): params → %s", self, alias, params)
            except KeyError:
                raise InvalidStorageError(
                    f"Could not find config for '{alias}' in settings.STORAGES."
                )
            storage = self.create_storage(params)
            logger.debug("__getitem__(self=%s,alias=%s): storage → %s", self, alias, storage)
            self._storages[alias] = storage
            logger.debug("<<< Exiting __getitem__(alias=%s)", alias)
            return storage

    def create_storage(self, params):
        logger.debug(">>> Entering create_storage(params=%s)", params)
        logger.debug("create_storage(self=%s,params=%s): storage_cls → %s", self, params, storage_cls)
        logger.debug("create_storage(params=%s): storage_cls → %s", params, storage_cls)
        params = params.copy()
        logger.debug("create_storage(params=%s): params → %s", params, params)
        backend = params.pop("BACKEND")
        logger.debug("create_storage(params=%s): backend → %s", params, backend)
        logger.debug("create_storage(self=%s,params=%s): backend → %s", self, params, backend)
        options = params.pop("OPTIONS", {})
        logger.debug("create_storage(params=%s): options → %s", params, options)
        logger.debug("create_storage(self=%s,params=%s): options → %s", self, params, options)
        try:
            storage_cls = import_string(backend)
        except ImportError as e:
            raise InvalidStorageError(f"Could not find backend {backend!r}: {e}") from e
        logger.debug("<<< Exiting create_storage(params=%s)", params)
        logger.error("Exception in create_storage(params=%s): %s", params, str(e), exc_info=True)
        return storage_cls(**options)
