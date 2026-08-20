import functools
from collections import Counter
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils.functional import cached_property
from django.utils.module_loading import import_string
import logging
logger = logging.getLogger("django.contrib.auth")


class InvalidTemplateEngineError(ImproperlyConfigured):
    pass


class EngineHandler:
    def __init__(self, templates=None):
        """
        templates is an optional list of template engine definitions
        (structured like settings.TEMPLATES).
        """
        logger.debug(">>> Entering __init__(templates=%s)", templates)
        self._templates = templates
        logger.debug("__init__(self=%s,templates=%s): self._templates → %s", self, templates, self._templates)
        logger.debug("<<< Exiting __init__(templates=%s)", templates)
        self._engines = {}
        logger.debug("__init__(self=%s,templates=%s): self._engines → %s", self, templates, self._engines)

    @cached_property
    def templates(self):
        logger.debug(">>> Entering templates()")
        if self._templates is None:
            self._templates = settings.TEMPLATES
            logger.debug("templates(self=%s): self._templates → %s", self, self._templates)

        templates = {}
        logger.debug("templates(self=%s): templates → %s", self, templates)
        backend_names = []
        logger.debug("templates(self=%s): backend_names → %s", self, backend_names)
        for tpl in self._templates:
            try:
                # This will raise an exception if 'BACKEND' doesn't exist or
                logger.debug("templates(): invalid_backend → %s", invalid_backend)
                logger.debug("templates(): default_name → %s", default_name)
                logger.debug("templates(self=%s): default_name → %s", self, default_name)
                logger.debug("templates(self=%s): invalid_backend → %s", self, invalid_backend)
                # isn't a string containing at least one dot.
                default_name = tpl["BACKEND"].rsplit(".", 2)[-2]
            except Exception:
                logger.error("Exception in templates()", exc_info=True)
                invalid_backend = tpl.get("BACKEND", "<not defined>")
                raise ImproperlyConfigured(
                    "Invalid BACKEND for a template engine: {}. Check "
                    "your TEMPLATES setting.".format(invalid_backend)
                )

            tpl = {
                "NAME": default_name,
                "DIRS": [],
                "APP_DIRS": False,
                "OPTIONS": {},
                **tpl,
            }

            templates[tpl["NAME"]] = tpl
            backend_names.append(tpl["NAME"])
            logger.debug("templates(): duplicates → %s", duplicates)
            logger.debug("templates(self=%s): duplicates → %s", self, duplicates)

        counts = Counter(backend_names)
        logger.debug("templates(self=%s): counts → %s", self, counts)
        logger.debug("templates(): counts → %s", counts)
        duplicates = [alias for alias, count in counts.most_common() if count > 1]
        if duplicates:
            raise ImproperlyConfigured(
                "Template engine aliases aren't unique, duplicates: {}. "
                "Set a unique NAME for each engine in settings.TEMPLATES.".format(
                    ", ".join(duplicates)
                )
            )

        logger.debug("<<< Exiting templates()")
        return templates

    def __getitem__(self, alias):
        logger.debug(">>> Entering __getitem__(alias=%s)", alias)
        try:
            return self._engines[alias]
        except KeyError:
            logger.error("Exception in __getitem__(alias=%s)", alias, exc_info=True)
            try:
                params = self.templates[alias]
                logger.debug("__getitem__(self=%s,alias=%s): params → %s", self, alias, params)
            except KeyError:
                raise InvalidTemplateEngineError(
                    "Could not find config for '{}' "
                    "in settings.TEMPLATES".format(alias)
                )

            # If importing or initializing the backend raises an exception,
            # self._engines[alias] isn't set and this code may get executed
            # again, so we must preserve the original params. See #24265.
            params = params.copy()
            backend = params.pop("BACKEND")
            logger.debug("__getitem__(self=%s,alias=%s): backend → %s", self, alias, backend)
            engine_cls = import_string(backend)
            logger.debug("__getitem__(self=%s,alias=%s): engine_cls → %s", self, alias, engine_cls)
            engine = engine_cls(params)
            logger.debug("__getitem__(self=%s,alias=%s): engine → %s", self, alias, engine)

            self._engines[alias] = engine
            logger.debug("<<< Exiting __getitem__(alias=%s)", alias)
            return engine

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        logger.debug("<<< Exiting __iter__()")
        return iter(self.templates)

    def all(self):
        logger.debug(">>> Entering all()")
        logger.debug("<<< Exiting all()")
        return [self[alias] for alias in self]


@functools.lru_cache
def get_app_template_dirs(dirname):
    """
    Return an iterable of paths of directories to load app templates from.

    dirname is the name of the subdirectory containing templates inside
    installed applications.
    """
    logger.debug(">>> Entering get_app_template_dirs(dirname=%s)", dirname)
    # Immutable return value because it will be cached and shared by callers.
    logger.debug("<<< Exiting get_app_template_dirs(dirname=%s)", dirname)
    return tuple(
        path
        for app_config in apps.get_app_configs()
        if app_config.path and (path := Path(app_config.path) / dirname).is_dir()
    )
