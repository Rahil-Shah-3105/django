"""
Wrapper for loading templates from "templates" directories in INSTALLED_APPS
packages.
"""

from django.template.utils import get_app_template_dirs

from .filesystem import Loader as FilesystemLoader
import logging
logger = logging.getLogger("django.contrib.auth")


class Loader(FilesystemLoader):
    def get_dirs(self):
        logger.debug(">>> Entering get_dirs()")
        logger.debug("<<< Exiting get_dirs()")
        return get_app_template_dirs("templates")
