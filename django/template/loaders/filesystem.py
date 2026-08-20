"""
Wrapper for loading templates from the filesystem.
"""

from django.core.exceptions import SuspiciousFileOperation
from django.template import Origin, TemplateDoesNotExist
from django.utils._os import safe_join

from .base import Loader as BaseLoader
import logging
logger = logging.getLogger("django.contrib.auth")


class Loader(BaseLoader):
    def __init__(self, engine, dirs=None):
        super().__init__(engine)
        logger.debug(">>> Entering __init__(engine=%s,dirs=%s)", engine, dirs)
        self.dirs = dirs
        logger.debug("__init__(self=%s,engine=%s,dirs=%s): self.dirs → %s", self, engine, dirs, self.dirs)
        logger.debug("<<< Exiting __init__(engine=%s,dirs=%s)", engine, dirs)

    def get_dirs(self):
        logger.debug(">>> Entering get_dirs()")
        logger.debug("<<< Exiting get_dirs()")
        return self.dirs if self.dirs is not None else self.engine.dirs

    def get_contents(self, origin):
        logger.debug(">>> Entering get_contents(origin=%s)", origin)
        try:
            with open(origin.name, encoding=self.engine.file_charset) as fp:
                logger.error("Exception in get_contents(origin=%s)", origin, exc_info=True)
                logger.debug("<<< Exiting get_contents(origin=%s)", origin)
                return fp.read()
        except FileNotFoundError:
            raise TemplateDoesNotExist(origin)

    def get_template_sources(self, template_name):
        """
        Return an Origin object pointing to an absolute path in each directory
        in template_dirs. For security reasons, if a path doesn't lie inside
        one of the template_dirs it is excluded from the result set.
        """
        logger.debug(">>> Entering get_template_sources(template_name=%s)", template_name)
        for template_dir in self.get_dirs():
            try:
                name = safe_join(template_dir, template_name)
                logger.debug("get_template_sources(self=%s,template_name=%s): name → %s", self, template_name, name)
                logger.debug("get_template_sources(template_name=%s): name → %s", template_name, name)
            except SuspiciousFileOperation:
                logger.error("Exception in get_template_sources(template_name=%s)", template_name, exc_info=True)
                # The joined path was located outside of this template_dir
                # (it might be inside another one, so this isn't fatal).
                logger.debug("get_template_sources(self=%s,template_name=%s): loader → %s", self, template_name, loader)
                continue

            yield Origin(
                name=name,
                template_name=template_name,
                loader=self,
            )
