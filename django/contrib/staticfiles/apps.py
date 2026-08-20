from django.apps import AppConfig
from django.contrib.staticfiles.checks import check_finders, check_storages
from django.core import checks
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")


class StaticFilesConfig(AppConfig):
    name = "django.contrib.staticfiles"
    verbose_name = _("Static Files")
    ignore_patterns = ["CVS", ".*", "*~"]

    def ready(self):
        logger.debug(">>> Entering ready()")
        checks.register(check_finders, checks.Tags.staticfiles)
        logger.debug("<<< Exiting ready()")
        checks.register(check_storages, checks.Tags.staticfiles)
